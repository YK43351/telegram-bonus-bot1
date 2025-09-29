# bot/handlers/user_catalog.py
from __future__ import annotations

from aiogram import Router, F
from aiogram.filters import Command
from aiogram.filters.command import CommandObject
from aiogram.types import (
    Message,
    CallbackQuery,
    InlineKeyboardMarkup,
    InlineKeyboardButton,
)
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from bot import models as m

router = Router()


# -------------------------
# Helpers
# -------------------------
async def _ensure_user(session: AsyncSession, tg_id: int, username: str | None) -> m.User:
    """Найдёт пользователя по Telegram ID, при отсутствии — создаст."""
    q = await session.execute(select(m.User).where(m.User.telegram_id == tg_id))
    user = q.scalar_one_or_none()
    if user:
        # при желании можно обновлять username, если он изменился
        return user

    user = m.User(telegram_id=tg_id, username=username)
    session.add(user)
    await session.flush()  # чтобы получить user.id без отдельного select
    return user


async def _get_balance(session: AsyncSession, user_id: int) -> int:
    """Текущий баланс = сумма всех транзакций пользователя."""
    q = await session.execute(
        select(func.coalesce(func.sum(m.Transaction.amount), 0)).where(
            m.Transaction.user_id == user_id
        )
    )
    return int(q.scalar_one())


def _catalog_kb(rewards: list[m.Reward]) -> InlineKeyboardMarkup:
    rows: list[list[InlineKeyboardButton]] = []
    for r in rewards:
        title = r.title
        cost = r.cost_points
        stock = "-" if r.stock is None else str(r.stock)
        text = f"{title} · {cost} баллов · ост.: {stock}"
        rows.append(
            [
                InlineKeyboardButton(
                    text=text,
                    callback_data=f"cat:redeem:{r.id}",
                )
            ]
        )
    return InlineKeyboardMarkup(inline_keyboard=rows)


# -------------------------
# /catalog
# -------------------------
@router.message(Command("catalog"))
async def catalog_cmd(message: Message, session: AsyncSession):
    """Показывает список доступных наград с кнопками «Обменять»."""
    res = await session.execute(
        select(m.Reward)
        .where(m.Reward.is_active.is_(True))
        .order_by(m.Reward.cost_points.asc(), m.Reward.title.asc())
        .limit(50)
    )
    rewards = list(res.scalars())

    if not rewards:
        await message.answer("Каталог пуст. Загляни позже 🙏")
        return

    await message.answer(
        "Доступные награды. Нажми на нужную строку, чтобы оформить заявку:",
        reply_markup=_catalog_kb(rewards),
    )


# -------------------------
# /redeem <reward_id>
# -------------------------
@router.message(Command("redeem"))
async def redeem_cmd(message: Message, session: AsyncSession, command: CommandObject | None):
    """Создаёт заявку на обмен по указанному ID награды."""
    if not command or not command.args:
        await message.answer("Использование: <code>/redeem &lt;id награды&gt;</code>")
        return

    try:
        reward_id = int(command.args.strip())
    except ValueError:
        await message.answer("ID награды должен быть числом.")
        return

    await _redeem_flow(message, session, reward_id)


# -------------------------
# Callback из каталога
# -------------------------
@router.callback_query(F.data.startswith("cat:redeem:"))
async def on_catalog_redeem(cb: CallbackQuery, session: AsyncSession):
    _, _, rid = cb.data.split(":")
    reward_id = int(rid)

    # Переиспользуем ту же логику, что и в /redeem
    msg = cb.message
    if msg is None:
        await cb.answer("Не удалось обработать запрос", show_alert=True)
        return

    await _redeem_flow(msg, session, reward_id, via_callback=cb)


# -------------------------
# Основной поток оформления заявки
# -------------------------
async def _redeem_flow(
    message: Message,
    session: AsyncSession,
    reward_id: int,
    via_callback: CallbackQuery | None = None,
):
    tg = message.from_user
    if not tg:
        # теоретически бывает в сервисных апдейтах
        if via_callback:
            await via_callback.answer("Не удалось определить пользователя", show_alert=True)
        else:
            await message.answer("Не удалось определить пользователя")
        return

    user = await _ensure_user(session, tg.id, tg.username)

    reward = await session.get(m.Reward, reward_id)
    if not reward or not reward.is_active:
        text = "Награда не найдена или отключена."
        if via_callback:
            await via_callback.answer(text, show_alert=True)
        else:
            await message.answer(text)
        return

    # Проверяем остаток (если ограничен)
    if reward.stock is not None and reward.stock <= 0:
        text = "К сожалению, этой награды временно нет в наличии."
        if via_callback:
            await via_callback.answer(text, show_alert=True)
        else:
            await message.answer(text)
        return

    # Проверяем баланс
    balance = await _get_balance(session, user.id)
    if balance < reward.cost_points:
        text = (
            f"Не хватает баллов для обмена.\n"
            f"Нужно: <b>{reward.cost_points}</b>, ваш баланс: <b>{balance}</b>."
        )
        if via_callback:
            await via_callback.answer("Недостаточно баллов", show_alert=True)
            # Дополнительно продублируем сообщением
            await message.answer(text)
        else:
            await message.answer(text)
        return

    # Создаём заявку (pending)
    red = m.Redemption(
        user_id=user.id,
        reward_id=reward.id,
        points_spent=reward.cost_points,
        status=m.RedemptionStatus.pending,
    )
    session.add(red)

    # По желанию можем зарезервировать 1 шт. на складе (soft-lock),
    # чтобы никто другой не забрал последнюю:
    if reward.stock is not None and reward.stock > 0:
        reward.stock -= 1

    await session.commit()

    reply = (
        "Заявка создана ✅\n\n"
        f"Награда: <b>{reward.title}</b>\n"
        f"Стоимость: <b>{reward.cost_points}</b> баллов\n"
        f"Текущий баланс: <b>{balance}</b> баллов\n\n"
        "Статус: <b>в ожидании подтверждения администратора</b>."
    )
    if via_callback:
        await via_callback.answer("Заявка создана")
        await message.answer(reply)
    else:
        await message.answer(reply)
