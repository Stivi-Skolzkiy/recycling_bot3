
from html import escape

from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import StatesGroup, State

from services.catalog import (
    get_categories,
    get_administrative_districts,
    get_districts,
    get_points_by_category_and_district,
    get_nearby_points_by_category,
)

from services.favorites import add_favorite

from keyboards.catalog import (
    get_categories_keyboard,
    get_administrative_districts_keyboard,
    get_districts_keyboard,
    get_location_keyboard,
)

from keyboards.favorites import (
    get_favorite_keyboard,
    get_favorite_added_keyboard,
)

from keyboards.main import get_main_keyboard


router = Router()


class SearchStates(StatesGroup):
    choosing_administrative_district = State()
    choosing_district = State()
    waiting_location = State()


# ==========================================
# НАЧАЛО ПОИСКА
# ==========================================

@router.message(F.text == "🔎 Найти пункт приёма")
async def start_search(message: Message, state: FSMContext):

    await state.clear()

    categories = await get_categories()

    if not categories:
        await message.answer(
            "Пока категории вторсырья не найдены.",
            reply_markup=get_main_keyboard()
        )
        return

    await message.answer(
        "♻️ Выбери категорию вторсырья:",
        reply_markup=get_categories_keyboard(categories)
    )


# ==========================================
# ОТМЕНА НА ЭТАПЕ ВЫБОРА КАТЕГОРИИ
# ==========================================

@router.callback_query(F.data == "category:cancel")
async def cancel_category_selection(
    callback: CallbackQuery,
    state: FSMContext
):

    await state.clear()

    await callback.answer("Поиск отменён.")

    await callback.message.edit_reply_markup(
        reply_markup=None
    )

    await callback.message.answer(
        "Поиск отменён. Возвращаемся в главное меню.",
        reply_markup=get_main_keyboard()
    )


# ==========================================
# ВЫБОР КАТЕГОРИИ
# ==========================================

@router.callback_query(F.data.startswith("category:"))
async def choose_category(
    callback: CallbackQuery,
    state: FSMContext
):

    try:
        category_id = int(callback.data.split(":")[1])
    except (ValueError, IndexError):
        await callback.answer(
            "Некорректная категория.",
            show_alert=True
        )
        return

    await state.update_data(category_id=category_id)

    await state.set_state(SearchStates.waiting_location)

    await callback.answer()

    await callback.message.edit_reply_markup(
        reply_markup=None
    )

    await callback.message.answer(
        "📍 Как будем искать пункты приёма?\n\n"
        "Можешь отправить свою геолокацию "
        "или выбрать административный округ и район вручную.",
        reply_markup=get_location_keyboard()
    )


# ==========================================
# ПОЛУЧЕНИЕ ГЕОЛОКАЦИИ
# ==========================================

@router.message(
    SearchStates.waiting_location,
    F.location
)
async def receive_location(
    message: Message,
    state: FSMContext
):

    latitude = message.location.latitude
    longitude = message.location.longitude

    data = await state.get_data()
    category_id = data.get("category_id")

    if category_id is None:
        await state.clear()

        await message.answer(
            "⚠️ Не удалось определить выбранную категорию. "
            "Начни поиск заново.",
            reply_markup=get_main_keyboard()
        )
        return

    # Ищем подходящие пункты в радиусе 5 км
    points = await get_nearby_points_by_category(
        category_id=category_id,
        latitude=latitude,
        longitude=longitude,
        radius_km=5.0,
        limit=20
    )

    # Если поблизости ничего не найдено
    if not points:

        await message.answer(
            "😔 Пока не удалось найти пункты приёма "
            "этой категории в радиусе 5 км.\n\n"
            "Возможно, рядом ещё нет пунктов с указанными "
            "координатами в нашей базе.\n\n"
            "Можешь попробовать выбрать район вручную "
            "или отправить другую геолокацию.",
            reply_markup=get_location_keyboard()
        )
        return

    # Поиск завершён
    await state.clear()

    await message.answer(
        f"✅ Найдено пунктов поблизости: {len(points)}\n\n"
        "Адреса отсортированы от ближайшего к дальнему:",
        reply_markup=get_main_keyboard()
    )

    # Выводим карточки найденных пунктов
    for point in points:

        name = escape(
            point["name"] or "Пункт приёма вторсырья"
        )

        address = escape(point["address"])

        district = escape(point["district_name"])

        categories = escape(
            point["accepted_categories"] or "Не указано"
        )

        distance = str(
            round(float(point["distance_km"]), 1)
        ).replace(".", ",")

        text = (
            f"♻️ <b>{name}</b>\n\n"
            f"📍 <b>Адрес:</b> {address}\n"
            f"🏙 <b>Район:</b> {district}\n"
            f"📏 <b>Расстояние:</b> {distance} км\n"
            f"♻️ <b>Принимают:</b> {categories}"
        )

        await message.answer(
            text,
            reply_markup=get_favorite_keyboard(point["id"]),
            parse_mode="HTML"
        )



# ==========================================
# РУЧНОЙ ВЫБОР АДМИНИСТРАТИВНОГО ОКРУГА
# ==========================================

@router.message(
    SearchStates.waiting_location,
    F.text == "🏙 Выбрать район вручную"
)
async def manual_district_selection(
    message: Message,
    state: FSMContext
):

    administrative_districts = await get_administrative_districts()

    if not administrative_districts:
        await message.answer(
            "Не удалось загрузить список административных округов. "
            "Попробуй позже."
        )
        return

    await state.set_state(
        SearchStates.choosing_administrative_district
    )

    await message.answer(
        "🏙 Выбери административный округ Москвы:",
        reply_markup=get_administrative_districts_keyboard(
            administrative_districts
        )
    )


# ==========================================
# ВОЗВРАТ К ВЫБОРУ СПОСОБА ПОИСКА
# ==========================================

@router.callback_query(
    SearchStates.choosing_administrative_district,
    F.data == "administrative_district:back"
)
async def back_to_location_selection(
    callback: CallbackQuery,
    state: FSMContext
):

    await state.set_state(SearchStates.waiting_location)

    await callback.answer()

    await callback.message.edit_reply_markup(
        reply_markup=None
    )

    await callback.message.answer(
        "📍 Выбери способ поиска:",
        reply_markup=get_location_keyboard()
    )


# ==========================================
# ОТМЕНА ПОИСКА НА ЭТАПЕ ВЫБОРА ОКРУГА
# ==========================================

@router.callback_query(
    SearchStates.choosing_administrative_district,
    F.data == "administrative_district:cancel"
)
async def cancel_administrative_district_selection(
    callback: CallbackQuery,
    state: FSMContext
):

    await state.clear()

    await callback.answer("Поиск отменён.")

    await callback.message.edit_reply_markup(
        reply_markup=None
    )

    await callback.message.answer(
        "Поиск отменён. Возвращаемся в главное меню.",
        reply_markup=get_main_keyboard()
    )


# ==========================================
# ВЫБОР АДМИНИСТРАТИВНОГО ОКРУГА
# ==========================================

@router.callback_query(
    SearchStates.choosing_administrative_district,
    F.data.startswith("administrative_district:")
)
async def choose_administrative_district(
    callback: CallbackQuery,
    state: FSMContext
):

    try:
        administrative_district_id = int(
            callback.data.split(":")[1]
        )
    except (ValueError, IndexError):
        await callback.answer(
            "Некорректный административный округ.",
            show_alert=True
        )
        return

    districts = await get_districts(
        administrative_district_id
    )

    if not districts:
        await callback.answer(
            "В этом округе пока нет добавленных районов.",
            show_alert=True
        )
        return

    await state.update_data(
        administrative_district_id=administrative_district_id
    )

    await state.set_state(SearchStates.choosing_district)

    await callback.answer()

    await callback.message.edit_reply_markup(
        reply_markup=None
    )

    await callback.message.answer(
        "🏙 Теперь выбери район:",
        reply_markup=get_districts_keyboard(districts)
    )


# ==========================================
# ВОЗВРАТ К ВЫБОРУ АДМИНИСТРАТИВНОГО ОКРУГА
# ==========================================

@router.callback_query(
    SearchStates.choosing_district,
    F.data == "district:back"
)
async def back_to_administrative_district_selection(
    callback: CallbackQuery,
    state: FSMContext
):

    administrative_districts = await get_administrative_districts()

    if not administrative_districts:
        await callback.answer(
            "Не удалось загрузить список округов.",
            show_alert=True
        )
        return

    await state.set_state(
        SearchStates.choosing_administrative_district
    )

    await callback.answer()

    await callback.message.edit_reply_markup(
        reply_markup=None
    )

    await callback.message.answer(
        "🏙 Выбери административный округ Москвы:",
        reply_markup=get_administrative_districts_keyboard(
            administrative_districts
        )
    )


# ==========================================
# ОТМЕНА ПОИСКА ИЗ СПИСКА РАЙОНОВ
# ==========================================

@router.callback_query(
    SearchStates.choosing_district,
    F.data == "district:cancel"
)
async def cancel_district_selection(
    callback: CallbackQuery,
    state: FSMContext
):

    await state.clear()

    await callback.answer("Поиск отменён.")

    await callback.message.edit_reply_markup(
        reply_markup=None
    )

    await callback.message.answer(
        "Поиск отменён. Возвращаемся в главное меню.",
        reply_markup=get_main_keyboard()
    )


# ==========================================
# ОТМЕНА ПОИСКА ЧЕРЕЗ ТЕКСТОВУЮ КНОПКУ
# ==========================================

@router.message(F.text == "❌ Отмена")
async def cancel_search(
    message: Message,
    state: FSMContext
):

    await state.clear()

    await message.answer(
        "Поиск отменён. Возвращаемся в главное меню.",
        reply_markup=get_main_keyboard()
    )


# ==========================================
# ВЫБОР РАЙОНА И ВЫВОД АДРЕСОВ
# ==========================================

@router.callback_query(
    SearchStates.choosing_district,
    F.data.startswith("district:")
)
async def choose_district(
    callback: CallbackQuery,
    state: FSMContext
):

    try:
        district_id = int(callback.data.split(":")[1])
    except (ValueError, IndexError):
        await callback.answer(
            "Некорректный район.",
            show_alert=True
        )
        return

    data = await state.get_data()

    category_id = data.get("category_id")
    administrative_district_id = data.get(
        "administrative_district_id"
    )

    if category_id is None or administrative_district_id is None:
        await callback.answer(
            "Поиск устарел. Начни его заново.",
            show_alert=True
        )

        await state.clear()
        return

    # Проверяем, что выбранный район относится
    # к выбранному административному округу.
    districts = await get_districts(
        administrative_district_id
    )

    valid_district_ids = {
        district["id"] for district in districts
    }

    if district_id not in valid_district_ids:
        await callback.answer(
            "Этот район не относится к выбранному округу.",
            show_alert=True
        )
        return

    points = await get_points_by_category_and_district(
        category_id=category_id,
        district_id=district_id
    )

    await state.clear()

    await callback.answer()

    await callback.message.edit_reply_markup(
        reply_markup=None
    )

    if not points:

        await callback.message.answer(
            "😔 В этом районе пока нет найденных пунктов "
            "приёма для выбранной категории.",
            reply_markup=get_main_keyboard()
        )

        return

    await callback.message.answer(
        f"✅ Найдено пунктов: {len(points)}\n\n"
        "Вот подходящие адреса:",
        reply_markup=get_main_keyboard()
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


# ==========================================
# ДОБАВЛЕНИЕ ПУНКТА В ИЗБРАННОЕ
# ==========================================

@router.callback_query(F.data.startswith("favorite:add:"))
async def add_point_to_favorites(callback: CallbackQuery):

    try:
        point_id = int(callback.data.split(":")[2])

        added = await add_favorite(
            telegram_user_id=callback.from_user.id,
            point_id=point_id
        )

        if added:
            original_text = escape(callback.message.text or "")

            await callback.message.edit_text(
                original_text +
                "\n\n❤️ <b>Пункт добавлен в избранное!</b>",
                reply_markup=get_favorite_added_keyboard(point_id),
                parse_mode="HTML"
            )

            await callback.answer(
                "Пункт добавлен в избранное!"
            )

        else:
            await callback.answer(
                "Этот пункт уже есть в избранном."
            )

    except Exception:
        await callback.answer(
            "Не удалось добавить пункт. Попробуй позже.",
            show_alert=True
        )
