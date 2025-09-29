# bot/handlers/common.py
from __future__ import annotations

from aiogram import Router, F
from aiogram.types import CallbackQuery
from sqlalchemy.ext.asyncio import AsyncSession

router = Router()


@router.callback_query(F.data.startswith("menu:"))
async def main_menu_dispatch(cb: CallbackQuery, session: AsyncSession):
    """
    Роутим в соответствующие разделы по callback_data из главного меню.
    """
    await cb.answer()
    action = cb.data.split(":", 1)[1]

    if action == "balance":
        from .user_balance import balance_cmd
        await balance_cmd(cb.message, session)
        return

    if action == "catalog":
        from .user_catalog import catalog_cmd
        await catalog_cmd(cb.message, session)
        return

    if action == "history":
        from .user_history import history_cmd
        await history_cmd(cb.message, session)
        return

    if action == "redeem":
        from .user_redeem import redeem_cmd
        await redeem_cmd(cb.message, session)
        return

    if action == "help":
        from .user_help import help_cmd
        await help_cmd(cb.message)
        return
