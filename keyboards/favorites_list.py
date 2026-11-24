
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton


def get_favorites_list_keyboard(point_id: int):
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="❌ Удалить из избранного",
                    callback_data=f"favorite:remove:{point_id}"
                )
            ]
        ]
    )
