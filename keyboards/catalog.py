
from aiogram.types import (
    InlineKeyboardMarkup,
    InlineKeyboardButton,
    ReplyKeyboardMarkup,
    KeyboardButton
)


def get_categories_keyboard(categories):
    """Клавиатура выбора категории."""

    buttons = []

    for category in categories:
        buttons.append([
            InlineKeyboardButton(
                text=category["name"],
                callback_data=f"category:{category['id']}"
            )
        ])

    buttons.append([
        InlineKeyboardButton(
            text="❌ Отмена",
            callback_data="category:cancel"
        )
    ])

    return InlineKeyboardMarkup(inline_keyboard=buttons)


def get_administrative_districts_keyboard(administrative_districts):
    """Клавиатура выбора административного округа."""

    buttons = []

    for district in administrative_districts:
        buttons.append([
            InlineKeyboardButton(
                text=f"{district['short_name']} — {district['name']}",
                callback_data=f"administrative_district:{district['id']}"
            )
        ])

    buttons.append([
        InlineKeyboardButton(
            text="⬅️ Назад",
            callback_data="administrative_district:back"
        )
    ])

    buttons.append([
        InlineKeyboardButton(
            text="❌ Отмена поиска",
            callback_data="administrative_district:cancel"
        )
    ])

    return InlineKeyboardMarkup(inline_keyboard=buttons)


def get_districts_keyboard(districts):
    """Клавиатура выбора района."""

    buttons = []

    for district in districts:
        buttons.append([
            InlineKeyboardButton(
                text=district["name"],
                callback_data=f"district:{district['id']}"
            )
        ])

    buttons.append([
        InlineKeyboardButton(
            text="⬅️ Назад",
            callback_data="district:back"
        )
    ])

    buttons.append([
        InlineKeyboardButton(
            text="❌ Отмена поиска",
            callback_data="district:cancel"
        )
    ])

    return InlineKeyboardMarkup(inline_keyboard=buttons)


def get_location_keyboard():
    """Клавиатура выбора способа поиска."""

    return ReplyKeyboardMarkup(
        keyboard=[
            [
                KeyboardButton(
                    text="📍 Отправить мою геолокацию",
                    request_location=True
                )
            ],
            [
                KeyboardButton(
                    text="🏙 Выбрать район вручную"
                )
            ],
            [
                KeyboardButton(
                    text="❌ Отмена"
                )
            ]
        ],
        resize_keyboard=True,
        one_time_keyboard=False
    )
