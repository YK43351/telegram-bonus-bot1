# bot/handlers/admin_codes.py
from __future__ import annotations

import secrets
import string

from aiogram import Router
from aiogram.filters import Command, Filter
from aiogram.types import Message
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from bot import models as m
from bot.config import settings

router = Router()

class IsAdmin(Filter):
    async def __call__(self, message: Message) -> bool:
        return message.from_user and message.from_user.id in set(settings.admin_ids)

def _gen_code(n: int = 10) -> str:
    alphabet = string.ascii_uppercase + string.digits
    return "".join(secrets.choice(alphabet) for _ in range(n))

@router.message(Command("gen"), IsAdmin())
async def gen_codes(message: Message, session: AsyncSession):
    """
    /gen <count> <value>  — создать N кодов по <value> баллов
    """
    parts = (message.text or "").split()
    if len(parts) != 3 or not parts[1].isdigit() or not parts[2].isdigit():
        await message.answer("Использование: <code>/gen 20 50</code>")
        return
    count, value = int(parts[1]), int(parts[2])
    if count <= 0 or value <= 0 or count > 5000:
        await message.answer("Неадекватные параметры.")
        return

    created = []
    for _ in range(count):
        code = _gen_code(10)
        session.add(m.Code(code=code, value=value, state=m.CodeState.new))
        created.append(code)

    await session.commit()

    # Можно выдавать CSV или просто текстом
    if len(created) <= 100:
        await message.answer("Создано кодов:\n" + "\n".join(created))
    else:
        await message.answer(f"Создано кодов: {len(created)}. Первые 100:\n" + "\n".join(created[:100]))

@router.message(Command("codes"), IsAdmin())
async def codes_list(message: Message, session: AsyncSession):
    res = await session.execute(select(m.Code).order_by(m.Code.created_at.desc()).limit(50))
    items = list(res.scalars())
    if not items:
        await message.answer("Коды не найдены.")
        return
    lines = []
    for c in items:
        state = getattr(c.state, "value", str(c.state))
        lines.append(f"{c.code} · {c.value} баллов · {state}")
    await message.answer("\n".join(lines))
