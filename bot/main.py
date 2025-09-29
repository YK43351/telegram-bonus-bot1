# bot/main.py
from __future__ import annotations

import os
import sys
import asyncio
import logging

# ---- Windows fix: Psycopg + asyncio ----
if sys.platform.startswith("win"):
    asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.types import BotCommand

from bot.handlers import register_handlers
from bot.middlewares.db_session import DbSessionMiddleware
from bot.db import async_session


async def _set_commands(bot: Bot) -> None:
    """Задаём список команд в меню бота."""
    commands = [
        BotCommand(command="start",   description="Запустить бота / активировать код"),
        BotCommand(command="balance", description="Мой баланс"),
        BotCommand(command="catalog", description="Каталог наград"),
        BotCommand(command="history", description="История операций"),
        BotCommand(command="help",    description="Помощь"),
    ]
    await bot.set_my_commands(commands)


async def main() -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s"
    )

    bot_token = os.getenv("BOT_TOKEN")
    if not bot_token:
        raise RuntimeError("Переменная окружения BOT_TOKEN не задана.")

    # Инициализация бота (parse_mode задаём через DefaultBotProperties)
    bot = Bot(token=bot_token, default=DefaultBotProperties(parse_mode=ParseMode.HTML))
    dp = Dispatcher()

    # Middleware для выдачи AsyncSession в хэндлеры
    dp.update.middleware(DbSessionMiddleware(async_session))

    # Регистрируем все роутеры
    register_handlers(dp)

    # Команды и запуск
    await _set_commands(bot)
    await bot.delete_webhook(drop_pending_updates=True)  # чистим висящие апдейты
    logging.info("Start polling")
    await dp.start_polling(
        bot,
        allowed_updates=dp.resolve_used_update_types()
    )


if __name__ == "__main__":
    asyncio.run(main())
