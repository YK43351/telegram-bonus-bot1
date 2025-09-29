# bot/handlers/user_help.py
from aiogram import Router
from aiogram.filters import Command
from aiogram.types import Message

router = Router(name=__name__)

@router.message(Command("help"))
async def help_cmd(message: Message):
    await message.answer(
        "ℹ️ <b>Как пользоваться ботом</b>\n\n"
        "<b>/start &lt;код&gt;</b> — зарегистрироваться и активировать бонусный код.\n"
        "<b>/balance</b> — посмотреть текущий баланс.\n"
        "<b>/catalog</b> — каталог доступных наград.\n"
        "<b>/history</b> — история операций.\n\n"
        "Чтобы активировать код с лендинга — нажмите кнопку «Активировать бонус», "
        "вы попадёте в бота с предзаполненным /start."
    )
