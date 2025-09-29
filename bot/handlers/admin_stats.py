# bot/handlers/admin_stats.py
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

@router.message(Command("stats"), IsAdmin())
async def stats_cmd(message: Message, session: AsyncSession):
    users = await session.scalar(select(func.count()).select_from(m.User))
    codes_total = await session.scalar(select(func.count()).select_from(m.Code))
    codes_used = await session.scalar(
        select(func.count()).select_from(m.Code).where(m.Code.state == m.CodeState.used)
    )
    tx_sum = await session.scalar(select(func.coalesce(func.sum(m.Transaction.amount), 0)))
    red_total = await session.scalar(select(func.count()).select_from(m.Redemption))
    red_fulfilled = await session.scalar(
        select(func.count()).select_from(m.Redemption).where(m.Redemption.status == m.RedemptionStatus.fulfilled)
    )

    await message.answer(
        "📊 <b>Статистика</b>\n"
        f"Пользователей: <b>{users}</b>\n"
        f"Кодов: <b>{codes_total}</b> (использовано: <b>{codes_used}</b>)\n"
        f"Выдано/списано баллов (сумма по транзакциям): <b>{tx_sum}</b>\n"
        f"Заявок на призы: <b>{red_total}</b> (выдано: <b>{red_fulfilled}</b>)"
    )
