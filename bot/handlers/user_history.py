# bot/handlers/user_history.py
from __future__ import annotations

from aiogram import Router
from aiogram.filters import Command
from aiogram.types import Message
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from bot import models as m

router = Router()


async def _get_user_by_tg(session: AsyncSession, tg_id: int) -> m.User | None:
    res = await session.execute(
        select(m.User).where(m.User.telegram_id == tg_id)
    )
    return res.scalar_one_or_none()


@router.message(Command("history"))
async def history_cmd(message: Message, session: AsyncSession):
    """Показывает последние операции пользователя."""
    user = await _get_user_by_tg(session, message.from_user.id)
    if not user:
        await message.answer("Вы ещё не зарегистрированы. Нажмите /start, чтобы начать.")
        return

    res = await session.execute(
        select(m.Transaction)
        .where(m.Transaction.user_id == user.id)
        .order_by(m.Transaction.created_at.desc())
        .limit(20)
    )
    items = res.scalars().all()

    if not items:
        await message.answer("История пуста.")
        return

    lines = []
    for t in items:
        sign = "➕" if t.amount >= 0 else "➖"
        kind = t.kind.value if hasattr(t.kind, "value") else str(t.kind)
        ref = f" · {t.ref_code}" if t.ref_code else ""
        lines.append(f"{t.created_at:%d.%m %H:%M} {sign}{abs(t.amount)} · {kind}{ref}")

    await message.answer("Последние операции:\n" + "\n".join(lines))
