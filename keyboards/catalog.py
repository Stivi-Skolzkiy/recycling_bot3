
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton


def get_categories_keyboard(categories):
    buttons = []

    for category in categories:
        buttons.append([
            InlineKeyboardButton(
                text=category["name"],
                callback_data=f"category:{category['id']}"
            )
        ])

    return InlineKeyboardMarkup(inline_keyboard=buttons)


def get_districts_keyboard(districts):
    buttons = []

    for district in districts:
        buttons.append([
            InlineKeyboardButton(
                text=district["name"],
                callback_data=f"district:{district['id']}"
            )
        ])

    return InlineKeyboardMarkup(inline_keyboard=buttons)
