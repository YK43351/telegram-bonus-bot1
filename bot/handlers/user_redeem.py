# bot/handlers/user_redeem.py
from __future__ import annotations

from aiogram import Router
from aiogram.filters import Command
from aiogram.types import Message
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from bot import models as m

router = Router()


async def _get_user(session: AsyncSession, tg_id: int) -> m.User | None:
    q = await session.execute(select(m.User).where(m.User.telegram_id == tg_id))
    return q.scalar_one_or_none()


@router.message(Command("redeem"))
async def redeem_cmd(message: Message, session: AsyncSession) -> None:
    """
    /redeem — показать заявки пользователя (pending/approved/rejected/fulfilled)
    """
    user = await _get_user(session, message.from_user.id)
    if not user:
        await message.answer("Вы ещё не зарегистрированы. Нажмите /start.")
        return

    q = await session.execute(
        select(m.Redemption)
        .where(m.Redemption.user_id == user.id)
        .order_by(m.Redemption.created_at.desc())
        .limit(20)
    )
    items = list(q.scalars())

    if not items:
        await message.answer("Заявок пока нет.")
        return

    lines: list[str] = []
    for r in items:
        reward = await session.get(m.Reward, r.reward_id)
        status = r.status.value if hasattr(r.status, "value") else str(r.status)
        title = reward.title if reward else f"id={r.reward_id}"
        lines.append(
            f"#{r.id} • {title} • {r.points_spent} баллов • {status} • {r.created_at:%d.%m %H:%M}"
        )

    await message.answer("Ваши заявки:\n" + "\n".join(lines))
