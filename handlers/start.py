from aiogram import Router
from aiogram.filters import CommandStart
from aiogram.types import Message

from keyboards.main import get_main_keyboard


router = Router()


@router.message(CommandStart())
async def start_command(message: Message):
    """Приветствие пользователя и отображение главного меню."""

    await message.answer(
        text=(
            "🌱Добро пожаловать в ЭкоПомощник СВАО!\n\n"
            "Я помогу тебе найти пункты приёма вторсырья "
            "в районах Северо-Восточного административного округа Москвы.\n\n"
            "С помощью бота ты сможешь:\n"
            "♻️ Находить пункты приёма вторсырья.\n"
            "❤️ Сохранять адреса в избранное.\n"
            "⚠️ Сообщать о проблемах с пунктами.\n\n"
            "Выбери нужное действие в меню ниже 👇"
        ),
        reply_markup=get_main_keyboard()
    )