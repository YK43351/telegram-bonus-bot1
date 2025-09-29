# bot/keyboards/common.py
from aiogram.utils.keyboard import InlineKeyboardBuilder

def main_menu():
    kb = InlineKeyboardBuilder()
    kb.button(text="🎁 Активировать бонус", url="https://t.me/astraBonusbot")
    kb.button(text="💰 Баланс",   callback_data="menu:balance")
    kb.button(text="🏆 Каталог",  callback_data="menu:catalog")
    kb.button(text="📜 История",  callback_data="menu:history")
    kb.button(text="🎟 Мои заявки", callback_data="menu:redeem")
    kb.button(text="❓ Помощь",   callback_data="menu:help")
    kb.adjust(1, 2, 2, 1)  # раскладка рядов
    return kb.as_markup()
