
from html import escape

from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import StatesGroup, State

from services.catalog import (
    get_categories,
    get_districts,
    get_points_by_category_and_district,
)

from services.favorites import add_favorite

from keyboards.catalog import (
    get_categories_keyboard,
    get_districts_keyboard,
)

from keyboards.favorites import get_favorite_keyboard


router = Router()


class SearchStates(StatesGroup):
    choosing_district = State()


# Начало поиска
@router.message(F.text == "🔎 Найти пункт приёма")
async def start_search(message: Message, state: FSMContext):
    await state.clear()

    categories = await get_categories()

    if not categories:
        await message.answer("Пока категории вторсырья не найдены.")
        return

    await message.answer(
        "♻️ Выбери категорию вторсырья:",
        reply_markup=get_categories_keyboard(categories)
    )


# Выбор категории
@router.callback_query(F.data.startswith("category:"))
async def choose_category(callback: CallbackQuery, state: FSMContext):
    category_id = int(callback.data.split(":")[1])

    await state.update_data(category_id=category_id)
    await state.set_state(SearchStates.choosing_district)

    districts = await get_districts()

    if not districts:
        await callback.answer("Список районов пока пуст.")
        return

    await callback.message.edit_text(
        "📍 Теперь выбери свой район:",
        reply_markup=get_districts_keyboard(districts)
    )

    await callback.answer()


# Выбор района и вывод адресов
@router.callback_query(
    SearchStates.choosing_district,
    F.data.startswith("district:")
)
async def choose_district(callback: CallbackQuery, state: FSMContext):
    district_id = int(callback.data.split(":")[1])

    data = await state.get_data()
    category_id = data.get("category_id")

    if category_id is None:
        await callback.answer(
            "Поиск устарел. Начни его заново.",
            show_alert=True
        )
        await state.clear()
        return

    points = await get_points_by_category_and_district(
        category_id=category_id,
        district_id=district_id
    )

    await state.clear()
    await callback.answer()

    if not points:
        await callback.message.edit_text(
            "😔 В этом районе пока нет найденных пунктов "
            "приёма для выбранной категории."
        )
        return

    await callback.message.edit_text(
        f"✅ Найдено пунктов: {len(points)}\n\n"
        "Вот подходящие адреса:"
    )

    for point in points:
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

        await callback.message.answer(
            text,
            reply_markup=get_favorite_keyboard(point["id"]),
            parse_mode="HTML"
        )


# Добавление пункта в избранное
@router.callback_query(F.data.startswith("favorite:add:"))
async def add_point_to_favorites(callback: CallbackQuery):
    try:
        point_id = int(callback.data.split(":")[2])

        added = await add_favorite(
            telegram_user_id=callback.from_user.id,
            point_id=point_id
        )

        if added:
            await callback.answer("❤️ Пункт добавлен в избранное!")
        else:
            await callback.answer("Этот пункт уже есть в избранном.")

    except Exception:
        await callback.answer(
            "Не удалось добавить пункт. Попробуй позже.",
            show_alert=True
        )
