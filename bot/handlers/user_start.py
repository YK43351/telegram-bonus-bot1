from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from aiogram.filters import CommandStart
from sqlalchemy.ext.asyncio import AsyncSession
from bot.keyboards.common import main_menu
from bot import models as m
from sqlalchemy import select
from datetime import datetime

router = Router()

async def get_or_create_user(session: AsyncSession, message: Message) -> m.User:
    tg_id = message.from_user.id
    q = await session.execute(select(m.User).where(m.User.telegram_id == tg_id))
    user = q.scalar_one_or_none()
    if not user:
        user = m.User(telegram_id=tg_id, username=message.from_user.username)
        session.add(user)
        await session.flush()
    return user

async def redeem_code(session: AsyncSession, user: m.User, code_value: str) -> str:
    if not code_value:
        return "Код не передан."
    q = await session.execute(select(m.Code).where(m.Code.code == code_value))
    code = q.scalar_one_or_none()
    if not code:
        return "❌ Неверный код."

    if code.state != m.CodeState.new:
        return "⚠️ Этот код уже использован или отозван."

    code.state = m.CodeState.used
    code.used_by = user.id
    code.used_at = datetime.utcnow()
    session.add(m.Transaction(
        user_id=user.id,
        amount=code.value,
        kind=m.TransactionKind.code_redeem,
        ref_code=code.code,
        reason="Активация бонусного кода",
    ))
    return f"✅ Код активирован! Начислено {code.value} баллов."

@router.message(CommandStart())
async def start_cmd(message: Message, session: AsyncSession):
    user = await get_or_create_user(session, message)
    # код приходит как аргумент /start <code>
    parts = message.text.split(maxsplit=1)
    code_arg = parts[1].strip() if len(parts) > 1 else ""

    text = [f"Привет, {message.from_user.first_name}!\nЭто бонус-бот."]
    if code_arg:
        result = await redeem_code(session, user, code_arg)
        text.append(result)
    await session.commit()

    await message.answer("\n\n".join(text), reply_markup=main_menu())

# Инлайн-меню: Баланс, Каталог, История (кнопки из главного меню)
@router.callback_query(F.data == "balance")
async def cb_balance(cq: CallbackQuery, session: AsyncSession):
    await cq.answer()
    from sqlalchemy import func, select
    q = await session.execute(
        select(func.coalesce(func.sum(m.Transaction.amount), 0)).where(m.Transaction.user_id == cq.from_user.id)
    )
    balance = q.scalar_one()
    await cq.message.answer(f"Ваш баланс: {balance} баллов.")

@router.callback_query(F.data == "catalog")
async def cb_catalog(cq: CallbackQuery, session: AsyncSession):
    await cq.answer()
    from sqlalchemy import select
    q = await session.execute(select(m.Reward).where(m.Reward.is_active == True).order_by(m.Reward.cost_points))
    rewards = q.scalars().all()
    if not rewards:
        await cq.message.answer("Пока каталог пуст 🙈")
        return
    from bot.keyboards.admin import catalog_item_keyboard
    for r in rewards:
        await cq.message.answer(
            f"🏆 {r.title}\nЦена: {r.cost_points} баллов" + (f"\nОстаток: {r.stock}" if r.stock is not None else ""),
            reply_markup=catalog_item_keyboard(r.id)
        )

@router.callback_query(F.data == "history")
async def cb_history(cq: CallbackQuery, session: AsyncSession):
    await cq.answer()
    from sqlalchemy import select
    q = await session.execute(
        select(m.Transaction).where(m.Transaction.user_id == cq.from_user.id).order_by(m.Transaction.created_at.desc()).limit(15)
    )
    items = q.scalars().all()
    if not items:
        await cq.message.answer("История пуста.")
        return
    lines = []
    for t in items:
        sign = "➕" if t.amount >= 0 else "➖"
        lines.append(f"{t.created_at:%d.%m %H:%M} {sign}{abs(t.amount)} · {t.kind.value}{' · '+t.ref_code if t.ref_code else ''}")
    await cq.message.answer("Последние операции:\n" + "\n".join(lines))

# Команды-синонимы (на всякий случай)
@router.message(F.text == "/balance")
async def cmd_balance(message: Message, session: AsyncSession):
    await cb_balance(message.bot.callback_query_factory(message.chat.id, "balance"), session)

@router.message(F.text == "/catalog")
async def cmd_catalog(message: Message, session: AsyncSession):
    await cb_catalog(message.bot.callback_query_factory(message.chat.id, "catalog"), session)

@router.message(F.text == "/history")
async def cmd_history(message: Message, session: AsyncSession):
    await cb_history(message.bot.callback_query_factory(message.chat.id, "history"), session)
