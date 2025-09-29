# bot/handlers/admin_rewards.py
from __future__ import annotations

from aiogram import Router, F
from aiogram.filters import Command, Filter
from aiogram.types import Message, CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from bot import models as m
from bot.config import settings

router = Router()

class IsAdmin(Filter):
    async def __call__(self, message: Message) -> bool:
        return message.from_user and message.from_user.id in set(settings.admin_ids)

def _rewards_kb(items: list[m.Reward]) -> InlineKeyboardMarkup:
    rows = []
    for r in items:
        state = "✅" if r.is_active else "⛔"
        rows.append([
            InlineKeyboardButton(text=f"{state} {r.title} · {r.cost_points}",
                                 callback_data=f"adm:rew:{r.id}:toggle"),
            InlineKeyboardButton(text="✏️", callback_data=f"adm:rew:{r.id}:edit"),
        ])
    return InlineKeyboardMarkup(inline_keyboard=rows)

@router.message(Command("rewards"), IsAdmin())
async def rewards_list(message: Message, session: AsyncSession):
    res = await session.execute(select(m.Reward).order_by(m.Reward.id.asc()))
    items = list(res.scalars())
    if not items:
        await message.answer("Наград нет. Добавьте через /add_reward <название> <баллы>")
        return
    await message.answer("Награды:", reply_markup=_rewards_kb(items))

@router.message(Command("add_reward"), IsAdmin())
async def add_reward(message: Message, session: AsyncSession):
    args = (message.text or "").split(maxsplit=2)
    if len(args) < 3 or not args[2].strip():
        await message.answer("Использование: <code>/add_reward Описание_приза 100</code>")
        return

    *title_parts, last = args[1:]
    if last.isdigit():  # "Title cost"
        title = " ".join(title_parts) if len(title_parts) > 1 else title_parts[0]
        cost = int(last)
    else:
        # если последний — не число, значит невалидно
        await message.answer("Последний аргумент должен быть числом (стоимость в баллах).")
        return

    reward = m.Reward(title=title, cost_points=cost, is_active=True)
    session.add(reward)
    await session.commit()
    await message.answer(f"Добавлена награда: <b>{title}</b> за <b>{cost}</b> баллов.")

@router.callback_query(F.data.startswith("adm:rew:"))
async def rewards_cb(cb: CallbackQuery, session: AsyncSession):
    _, _, rid, action = cb.data.split(":")
    reward = await session.get(m.Reward, int(rid))
    if not reward:
        await cb.answer("Награда не найдена", show_alert=True)
        return

    if action == "toggle":
        reward.is_active = not reward.is_active
        await session.commit()
        await cb.answer("Статус изменён")
        # перерисовать лист
        res = await session.execute(select(m.Reward).order_by(m.Reward.id.asc()))
        items = list(res.scalars())
        await cb.message.edit_reply_markup(reply_markup=_rewards_kb(items))
    elif action == "edit":
        await cb.answer("Редактор можно добавить позже 😉", show_alert=True)
