
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton


def get_report_reasons_keyboard(point_id: int):
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="❌ Пункт закрыт",
                    callback_data=f"report:closed:{point_id}"
                )
            ],
            [
                InlineKeyboardButton(
                    text="📍 Неверный адрес",
                    callback_data=f"report:wrong_address:{point_id}"
                )
            ],
            [
                InlineKeyboardButton(
                    text="♻️ Не принимают эту категорию",
                    callback_data=f"report:category_not_accepted:{point_id}"
                )
            ],
            [
                InlineKeyboardButton(
                    text="💬 Другая проблема",
                    callback_data=f"report:comment:{point_id}"
                )
            ]
        ]
    )
