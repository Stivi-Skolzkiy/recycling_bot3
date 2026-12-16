
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton


# Клавиатура для карточки пункта приёма в результатах поиска
def get_favorite_keyboard(point_id: int):
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="❤️ В избранное",
                    callback_data=f"favorite:add:{point_id}"
                )
            ],
            [
                InlineKeyboardButton(
                    text="⚠️ Сообщить о проблеме",
                    callback_data=f"report_open:{point_id}"
                )
            ]
        ]
    )


# Клавиатура для карточки пункта в разделе «Избранное»
def get_favorite_item_keyboard(point_id: int):
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="💔 Удалить из избранного",
                    callback_data=f"favorite:remove:{point_id}"
                )
            ],
            [
                InlineKeyboardButton(
                    text="⚠️ Сообщить о проблеме",
                    callback_data=f"report_open:{point_id}"
                )
            ]
        ]
    )


# Кнопка возврата в главное меню
def get_favorites_menu_keyboard():
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="🏠 Главное меню",
                    callback_data="favorites:menu"
                )
            ]
        ]
    )
# Клавиатура для пункта, уже добавленного в избранное
def get_favorite_added_keyboard(point_id: int):
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="⚠️ Сообщить о проблеме",
                    callback_data=f"report_open:{point_id}"
                )
            ]
        ]
    )