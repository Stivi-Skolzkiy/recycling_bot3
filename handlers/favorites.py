
from html import escape

from aiogram import Router, F
from aiogram.types import Message, CallbackQuery

from services.favorites import (
    get_favorites,
    remove_favorite,
)

from keyboards.favorites import get_favorite_item_keyboard


router = Router()


# Просмотр избранных пунктов
@router.message(F.text == "❤️ Избранное")
async def show_favorites(message: Message):
    try:
        favorites = await get_favorites(message.from_user.id)

        if not favorites:
            await message.answer(
                "❤️ У тебя пока нет избранных пунктов.\n\n"
                "Добавить пункт можно с помощью кнопки "
                "«В избранное» в результатах поиска."
            )
            return

        await message.answer(
            f"❤️ <b>Твои избранные пункты</b>\n\n"
            f"Количество: {len(favorites)}",
            parse_mode="HTML"
        )

        for point in favorites:
            name = escape(
                point["name"] or "Пункт приёма вторсырья"
            )
            address = escape(point["address"])
            district = escape(point["district_name"])
            categories = escape(
                point["accepted_categories"] or "Не указано"
            )

            text = (
                f"♻️ <b>{name}</b>\n\n"
                f"📍 <b>Адрес:</b> {address}\n"
                f"🏙 <b>Район:</b> {district}\n"
                f"♻️ <b>Принимают:</b> {categories}"
            )

            await message.answer(
                text,
                reply_markup=get_favorite_item_keyboard(
                    point["id"]
                ),
                parse_mode="HTML"
            )

    except Exception:
        await message.answer(
            "Не удалось загрузить избранное. "
            "Попробуй немного позже."
        )


# Удаление пункта из избранного
@router.callback_query(F.data.startswith("favorite:remove:"))
async def remove_point_from_favorites(
    callback: CallbackQuery
):
    try:
        point_id = int(callback.data.split(":")[2])

        removed = await remove_favorite(
            telegram_user_id=callback.from_user.id,
            point_id=point_id
        )

        if removed:
            await callback.message.edit_text(
                "💔 Пункт удалён из избранного."
            )
            await callback.answer("Удалено из избранного.")
        else:
            await callback.answer(
                "Этот пункт уже отсутствует в избранном.",
                show_alert=True
            )

    except Exception:
        await callback.answer(
            "Не удалось удалить пункт. Попробуй позже.",
            show_alert=True
        )
