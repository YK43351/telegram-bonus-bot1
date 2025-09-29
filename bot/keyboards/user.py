# bot/keyboards/user.py
from aiogram.utils.keyboard import InlineKeyboardBuilder
from aiogram.types import InlineKeyboardMarkup

def main_menu() -> InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()
    # Кнопка на бота (если нужен диплинк — подставь ?start=CODE где нужно)
    kb.button(text="🎁 Активировать бонус", url="https://t.me/astraBonusbot")
    # Колбэки на разделы
    kb.button(text="💰 Баланс",     callback_data="menu:balance")
    kb.button(text="🏆 Каталог",    callback_data="menu:catalog")
    kb.button(text="📦 Мои заявки", callback_data="menu:redeem")
    kb.button(text="📜 История",    callback_data="menu:history")
    kb.button(text="ℹ️ Помощь",     callback_data="menu:help")

    # Раскладка: первая строка одна кнопка (бот), далее по 2 в ряд, в конце 1
    kb.adjust(1, 2, 2, 1)
    return kb.as_markup()
