from aiogram.utils.keyboard import InlineKeyboardBuilder

def catalog_item_keyboard(reward_id: int):
    kb = InlineKeyboardBuilder()
    kb.button(text="Обменять", callback_data=f"redeem:{reward_id}")
    return kb.as_markup()

def redeem_review_kb(redemption_id: int):
    kb = InlineKeyboardBuilder()
    kb.button(text="✅ Одобрить", callback_data=f"redeem-approve:{redemption_id}")
    kb.button(text="❌ Отклонить", callback_data=f"redeem-reject:{redemption_id}")
    kb.adjust(2)
    return kb.as_markup()

def reward_admin_row(reward_id: int, active: bool):
    kb = InlineKeyboardBuilder()
    if active:
        kb.button(text="🛑 Отключить", callback_data=f"reward-disable:{reward_id}")
    else:
        kb.button(text="✅ Включить", callback_data=f"reward-enable:{reward_id}")
    kb.button(text="✏️ Редактировать", callback_data=f"reward-edit:{reward_id}")
    return kb.as_markup()
