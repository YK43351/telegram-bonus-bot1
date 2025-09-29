# bot/handlers/admin_redeems.py
from __future__ import annotations

from aiogram import Router, F
from aiogram.filters import Command, BaseFilter
from aiogram.types import (
    Message,
    CallbackQuery,
    InlineKeyboardMarkup,
    InlineKeyboardButton,
)
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from bot import models as m
from bot.config import settings

router = Router()


# ---------- Фильтры ----------
class IsAdmin(BaseFilter):
    async def __call__(self, event: Message | CallbackQuery, **kwargs) -> bool:
        user = getattr(event, "from_user", None)
        return bool(user and user.id in set(settings.admin_ids))


# ---------- Утилиты ----------
def _kb_for_redemption(r: m.Redemption) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="✅ Одобрить", callback_data=f"adm:red:{r.id}:approve"
                ),
                InlineKeyboardButton(
                    text="❌ Отклонить", callback_data=f"adm:red:{r.id}:reject"
                ),
            ]
        ]
    )


def _enum_val(v) -> str:
    """Аккуратно берём .value у Enum, если это Enum."""
    return getattr(v, "value", str(v))


# ---------- Команды ----------
@router.message(Command("redeems"), IsAdmin())
async def list_redeems(message: Message, session: AsyncSession):
    """
    Показать список заявок со статусом pending.
    """
    res = await session.execute(
        select(m.Redemption)
        .where(m.Redemption.status == m.RedemptionStatus.pending)
        .order_by(m.Redemption.created_at.asc())
        .limit(50)
    )
    items = list(res.scalars())

    if not items:
        await message.answer("Заявок в ожидании нет.")
        return

    for r in items:
        user = await session.get(m.User, r.user_id)
        reward = await session.get(m.Reward, r.reward_id)

        user_line = (
            f"<code>{user.telegram_id}</code> @{user.username}" if user else "не найден"
        )
        reward_line = reward.title if reward else f"id={r.reward_id}"

        text = (
            f"Заявка <b>#{r.id}</b>\n"
            f"Пользователь: {user_line}\n"
            f"Награда: <b>{reward_line}</b> ({r.points_spent} баллов)\n"
            f"Статус: <b>{_enum_val(r.status)}</b>"
        )
        await message.answer(text, reply_markup=_kb_for_redemption(r))


# ---------- Коллбеки ----------
@router.callback_query(IsAdmin(), F.data.startswith("adm:red:"))
async def redeem_action(cb: CallbackQuery, session: AsyncSession):
    """
    Обработка кнопок «Одобрить/Отклонить».
    Формат callback_data: adm:red:<id>:approve|reject
    """
    parts = (cb.data or "").split(":")
    if len(parts) != 4:
        await cb.answer("Неверные данные", show_alert=True)
        return

    _, _, rid, action = parts
    try:
        rid_int = int(rid)
    except ValueError:
        await cb.answer("Неверный ID", show_alert=True)
        return

    red = await session.get(m.Redemption, rid_int)
    if not red:
        await cb.answer("Заявка не найдена", show_alert=True)
        return
    if red.status != m.RedemptionStatus.pending:
        await cb.answer("Эта заявка уже обработана", show_alert=True)
        return

    if action == "approve":
        # Создаём транзакцию на списание (окончательно списываем баллы)
        session.add(
            m.Transaction(
                user_id=red.user_id,
                amount=-abs(red.points_spent),
                kind=m.TransactionKind.reward_redeem,
                reason=f"Выдача награды #{red.reward_id}",
            )
        )
        red.status = m.RedemptionStatus.approved
        await session.commit()

        base_text = cb.message.html_text or cb.message.text or ""
        await cb.message.edit_text(base_text + "\n\n✅ Одобрено", reply_markup=None)
        await cb.answer("Одобрено")

    elif action == "reject":
        red.status = m.RedemptionStatus.rejected
        await session.commit()

        base_text = cb.message.html_text or cb.message.text or ""
        await cb.message.edit_text(base_text + "\n\n❌ Отклонено", reply_markup=None)
        await cb.answer("Отклонено")

    else:
        await cb.answer("Неизвестное действие", show_alert=True)
