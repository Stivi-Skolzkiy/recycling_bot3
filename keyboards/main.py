from aiogram.types import ReplyKeyboardMarkup, KeyboardButton


def get_main_keyboard():
    """Создаёт клавиатуру главного меню."""

    keyboard = [
        [
            KeyboardButton(text="🔎 Найти пункт приёма"),
        ],
        [
            KeyboardButton(text="❤️ Избранное"),
            KeyboardButton(text="⚠️ Сообщить о проблеме"),
        ],
        [
            KeyboardButton(text="ℹ️ О боте"),
        ],
    ]

    return ReplyKeyboardMarkup(
        keyboard=keyboard,
        resize_keyboard=True,
        input_field_placeholder="Выбери действие..."
    )