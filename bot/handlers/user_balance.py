# bot/handlers/user_balance.py
from __future__ import annotations

from aiogram import Router
from aiogram.filters import Command
from aiogram.types import Message
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from bot import models as m

router = Router()

async def _get_user(session: AsyncSession, tg_id: int) -> m.User | None:
    r = await session.execute(select(m.User).where(m.User.telegram_id == tg_id))
    return r.scalar_one_or_none()

@router.message(Command("balance"))
async def balance_cmd(message: Message, session: AsyncSession):
    user = await _get_user(session, message.from_user.id)
    if not user:
        await message.answer("Вы ещё не зарегистрированы. Нажмите /start, чтобы начать.")
        return

    # баланс = сумма amount по транзакциям
    q = await session.execute(
        select(func.coalesce(func.sum(m.Transaction.amount), 0)).where(m.Transaction.user_id == user.id)
    )
    balance = q.scalar_one()

    # 5 последних транзакций
    last = await session.execute(
        select(m.Transaction)
        .where(m.Transaction.user_id == user.id)
        .order_by(m.Transaction.created_at.desc())
        .limit(5)
    )
    tx = list(last.scalars())

    lines = [f"<b>Ваш баланс:</b> <b>{balance}</b> баллов"]
    if tx:
        lines.append("\nПоследние операции:")
        for t in tx:
            sign = "➕" if t.amount >= 0 else "➖"
            kind = getattr(t.kind, "value", str(t.kind))
            ref = f" · {t.ref_code}" if t.ref_code else ""
            lines.append(f"{t.created_at:%d.%m %H:%M} {sign}{abs(t.amount)} · {kind}{ref}")

    await message.answer("\n".join(lines))
