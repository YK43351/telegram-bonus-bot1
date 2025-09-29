# bot/handlers/admin_users.py
from __future__ import annotations

from aiogram import Router
from aiogram.filters import Command, Filter
from aiogram.types import Message
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from bot import models as m
from bot.config import settings

router = Router()

class IsAdmin(Filter):
    async def __call__(self, message: Message) -> bool:
        return message.from_user and message.from_user.id in set(settings.admin_ids)

@router.message(Command("users"), IsAdmin())
async def users_find(message: Message, session: AsyncSession):
    """
    /users <tg_id|username_fragment>
    """
    args = (message.text or "").split(maxsplit=1)
    if len(args) == 1:
        await message.answer("Использование: <code>/users 123456789</code> или <code>/users egor</code>")
        return
    needle = args[1].strip()

    stmt = select(m.User)
    if needle.isdigit():
        stmt = stmt.where(m.User.telegram_id == int(needle))
    else:
        stmt = stmt.where(m.User.username.ilike(f"%{needle}%"))

    res = await session.execute(stmt.order_by(m.User.id.desc()).limit(30))
    users = list(res.scalars())
    if not users:
        await message.answer("Ничего не найдено.")
        return

    out = []
    for u in users:
        bal = await session.scalar(
            select(func.coalesce(func.sum(m.Transaction.amount), 0)).where(m.Transaction.user_id == u.id)
        )
        out.append(f"ID: {u.id} · TG: <code>{u.telegram_id}</code> · @{u.username or '-'} · баланс: <b>{bal}</b>")
    await message.answer("\n".join(out))
