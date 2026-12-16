
import logging
from html import escape

from aiogram import Router, F
from aiogram.filters import Command
from aiogram.types import Message, CallbackQuery
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup

from config import settings

from services.reports import (
    get_reports,
    get_report_by_id,
    get_reports_count,
    get_report_counts,
    update_report_status,
)

from services.points import (
    get_points,
    get_points_count,
    get_point_by_id,
    get_point_category_ids,
    get_admin_districts,
    get_districts_by_admin,
    get_all_categories,
    add_point,
    update_point_field,
    update_point_categories,
    set_point_active,
)

from keyboards.admin import (
    get_admin_menu_keyboard,
    get_admin_reports_keyboard,
    get_admin_report_keyboard,
    get_admin_points_menu_keyboard,
    get_admin_points_keyboard,
    get_admin_point_keyboard,
    get_admin_districts_keyboard,
    get_admin_districts_list_keyboard,
    get_admin_categories_keyboard,
    get_admin_skip_keyboard,
    get_admin_point_confirm_keyboard,
    get_admin_point_edit_keyboard,
    get_admin_edit_cancel_keyboard,
    get_admin_points_area_keyboard,
    get_admin_points_district_keyboard,
)


logger = logging.getLogger(__name__)

router = Router()

PAGE_SIZE = 5
POINTS_PAGE_SIZE = 5


# ==========================================
# СОСТОЯНИЯ FSM
# ==========================================

class AdminPointSearch(StatesGroup):
    waiting_for_query = State()


class AdminPointAdd(StatesGroup):
    waiting_for_name = State()
    waiting_for_address = State()
    choosing_admin_district = State()
    choosing_district = State()
    choosing_categories = State()
    waiting_for_working_hours = State()
    waiting_for_description = State()
    confirming = State()


class AdminPointEdit(StatesGroup):
    waiting_for_value = State()
    choosing_admin_district = State()
    choosing_district = State()
    choosing_categories = State()


# ==========================================
# СТАТУСЫ И НАЗВАНИЯ
# ==========================================

STATUS_NAMES = {
    "pending": "🆕 Новое",
    "in_progress": "🔄 На рассмотрении",
    "confirmed": "✅ Подтверждено",
    "rejected": "❌ Не подтверждено",
}

REPORT_NAMES = {
    "closed": "❌ Пункт закрыт",
    "wrong_address": "📍 Неверный адрес",
    "category_not_accepted": "♻️ Не принимают эту категорию",
    "comment": "💬 Другая проблема",
}


# ==========================================
# ПРОВЕРКА ПРАВ АДМИНИСТРАТОРА
# ==========================================

def is_admin(user_id: int) -> bool:
    return (
        settings.admin_chat_id is not None
        and user_id == settings.admin_chat_id
    )


def get_status_name(status: str) -> str:
    return STATUS_NAMES.get(status, status)


# ==========================================
# ВСПОМОГАТЕЛЬНЫЕ ФУНКЦИИ
# ==========================================

async def show_point_card(
    message,
    point_id: int,
    status: str = "all",
    page: int = 0
):
    point = await get_point_by_id(point_id)

    if not point:
        await message.answer("Пункт не найден.")
        return

    await message.answer(
        format_admin_point(point),
        reply_markup=get_admin_point_keyboard(
            point_id,
            point["is_active"],
            status,
            page
        ),
        parse_mode="HTML"
    )


async def show_add_categories(message, state: FSMContext):
    categories = await get_all_categories()
    data = await state.get_data()
    selected_ids = data.get("category_ids", [])

    if not categories:
        await message.answer(
            "В базе данных пока нет категорий."
        )
        return

    await message.answer(
        "♻️ <b>Выберите категории</b>\n\n"
        "Можно выбрать несколько вариантов.\n"
        "Нажимайте на категории, чтобы отметить или снять отметку.\n\n"
        "После выбора нажмите «Продолжить».",
        reply_markup=get_admin_categories_keyboard(
            categories,
            selected_ids
        ),
        parse_mode="HTML"
    )


async def show_edit_categories(
    message,
    state: FSMContext,
    point_id: int
):
    categories = await get_all_categories()
    selected_ids = await get_point_category_ids(point_id)

    await state.update_data(
        point_id=point_id,
        category_ids=selected_ids,
        flow="edit"
    )

    await state.set_state(AdminPointEdit.choosing_categories)

    await message.answer(
        "♻️ <b>Изменение категорий</b>\n\n"
        "Выберите категории, которые принимает пункт.\n"
        "Можно отметить несколько вариантов.\n\n"
        "Нажмите «Продолжить», когда закончите.",
        reply_markup=get_admin_categories_keyboard(
            categories,
            selected_ids,
            callback_prefix=f"admin:points:edit:category:{point_id}"
        ),
        parse_mode="HTML"
    )


def format_point_summary(data: dict) -> str:
    name = escape(data.get("name") or "Не указано")
    address = escape(data.get("address") or "Не указан")
    admin_name = escape(data.get("admin_district_name") or "Не указан")
    district_name = escape(data.get("district_name") or "Не указан")
    working_hours = escape(data.get("working_hours") or "Не указаны")
    description = escape(data.get("description") or "Нет описания")
    categories = escape(data.get("category_names") or "Не указаны")

    return (
        "📋 <b>Проверьте данные нового пункта</b>\n\n"
        f"<b>Название:</b> {name}\n"
        f"📍 <b>Адрес:</b> {address}\n"
        f"🏙 <b>Административный округ:</b> {admin_name}\n"
        f"🏘 <b>Район:</b> {district_name}\n"
        f"♻️ <b>Категории:</b> {categories}\n"
        f"🕒 <b>График работы:</b> {working_hours}\n"
        f"📝 <b>Описание:</b> {description}\n\n"
        "Если всё правильно, нажмите «Сохранить пункт»."
    )


# ==========================================
# ФОРМАТИРОВАНИЕ ОБРАЩЕНИЙ
# ==========================================

def format_report(report) -> str:
    report_id = report["id"]

    point_name = escape(
        report["point_name"] or "Пункт приёма вторсырья"
    )

    address = escape(
        report["address"] or "Не указан"
    )

    district = escape(
        report["district_name"] or "Не указан"
    )

    comment = escape(
        report["comment"] or "Не оставлен"
    )

    reason = REPORT_NAMES.get(
        report["report_type"],
        "Неизвестная причина"
    )

    created_at = report["created_at"]

    if created_at:
        created_at = created_at.strftime("%d.%m.%Y %H:%M")
    else:
        created_at = "Не указана"

    status = get_status_name(report["status"])

    return (
        f"⚠️ <b>Обращение №{report_id}</b>\n\n"
        f"♻️ <b>Пункт:</b> {point_name}\n"
        f"📍 <b>Адрес:</b> {address}\n"
        f"🏙 <b>Район:</b> {district}\n\n"
        f"<b>Причина:</b> {reason}\n"
        f"💬 <b>Комментарий:</b> {comment}\n\n"
        f"🆔 <b>Telegram ID:</b> "
        f"{report['telegram_user_id']}\n"
        f"📅 <b>Дата:</b> {created_at}\n"
        f"📌 <b>Статус:</b> {status}"
    )


# ==========================================
# ФОРМАТИРОВАНИЕ ПУНКТОВ
# ==========================================

def format_admin_point(point):
    name = escape(
        point["display_name"] or "Пункт приёма"
    )

    address = escape(point["address"] or "Не указан")
    district = escape(point["district_name"] or "Не указан")

    admin_district = escape(
        point.get("administrative_district_name") or "Не указан"
    )

    working_hours = escape(
        point["working_hours"] or "Не указаны"
    )

    description = escape(
        point["description"] or "Нет описания"
    )

    categories = escape(
        point["categories"] or "Не указаны"
    )

    active = (
        "🟢 Активен"
        if point["is_active"]
        else "⚪ Неактивен"
    )

    verification = escape(
        point["verification_status"] or "Не указан"
    )

    return (
        f"♻️ <b>Пункт №{point['id']}</b>\n\n"
        f"<b>Название:</b> {name}\n"
        f"📍 <b>Адрес:</b> {address}\n"
        f"🏙 <b>Административный округ:</b> {admin_district}\n"
        f"🏘 <b>Район:</b> {district}\n"
        f"🕒 <b>Часы работы:</b> {working_hours}\n\n"
        f"♻️ <b>Категории:</b> {categories}\n"
        f"📝 <b>Описание:</b> {description}\n\n"
        f"<b>Состояние:</b> {active}\n"
        f"<b>Проверка:</b> {verification}"
    )


# ==========================================
# ГЛАВНОЕ МЕНЮ АДМИНИСТРАТОРА
# ==========================================

async def show_admin_menu(message: Message):
    counts = await get_report_counts()

    pending = counts.get("pending", 0)
    in_progress = counts.get("in_progress", 0)
    confirmed = counts.get("confirmed", 0)
    rejected = counts.get("rejected", 0)

    total = sum(counts.values())

    text = (
        "🛠 <b>Панель администратора</b>\n\n"
        "Добро пожаловать!\n\n"
        f"📋 Всего обращений: {total}\n"
        f"🆕 Новых: {pending}\n"
        f"🔄 На рассмотрении: {in_progress}\n"
        f"✅ Подтверждено: {confirmed}\n"
        f"❌ Не подтверждено: {rejected}\n\n"
        "Выберите необходимое действие:"
    )

    await message.answer(
        text,
        reply_markup=get_admin_menu_keyboard(),
        parse_mode="HTML"
    )


@router.message(Command("admin"))
async def open_admin_panel(
    message: Message,
    state: FSMContext
):
    await state.clear()

    if not message.from_user or not is_admin(message.from_user.id):
        await message.answer(
            "⛔ У вас нет доступа к панели администратора."
        )
        return

    if message.chat.type != "private":
        await message.answer(
            "Откройте личный чат с ботом, чтобы пользоваться панелью."
        )
        return

    try:
        await show_admin_menu(message)

    except Exception:
        logger.exception("Ошибка открытия панели администратора")
        await message.answer(
            "Не удалось открыть панель администратора."
        )


@router.callback_query(F.data == "admin:menu")
async def admin_menu_callback(
    callback: CallbackQuery,
    state: FSMContext
):
    if not is_admin(callback.from_user.id):
        await callback.answer("⛔ Нет доступа.", show_alert=True)
        return

    await state.clear()

    try:
        counts = await get_report_counts()

        pending = counts.get("pending", 0)
        in_progress = counts.get("in_progress", 0)
        confirmed = counts.get("confirmed", 0)
        rejected = counts.get("rejected", 0)
        total = sum(counts.values())

        text = (
            "🛠 <b>Панель администратора</b>\n\n"
            f"📋 Всего обращений: {total}\n"
            f"🆕 Новых: {pending}\n"
            f"🔄 На рассмотрении: {in_progress}\n"
            f"✅ Подтверждено: {confirmed}\n"
            f"❌ Не подтверждено: {rejected}\n\n"
            "Выберите необходимое действие:"
        )

        await callback.message.edit_text(
            text,
            reply_markup=get_admin_menu_keyboard(),
            parse_mode="HTML"
        )

    except Exception:
        logger.exception("Ошибка возврата в меню администратора")
        await callback.answer(
            "Не удалось открыть меню.",
            show_alert=True
        )
        return

    await callback.answer()


# ==========================================
# УПРАВЛЕНИЕ ОБРАЩЕНИЯМИ
# ==========================================

@router.callback_query(F.data.startswith("admin:list:"))
async def admin_list_reports(callback: CallbackQuery):
    if not is_admin(callback.from_user.id):
        await callback.answer("⛔ Нет доступа.", show_alert=True)
        return

    try:
        _, _, status, page_text = callback.data.split(":")

        page = max(0, int(page_text))

        if status == "all":
            db_status = None
            title = "📋 Все обращения"
        else:
            db_status = status
            title = get_status_name(status)

        total = await get_reports_count(db_status)

        total_pages = max(
            1,
            (total + PAGE_SIZE - 1) // PAGE_SIZE
        )

        if page >= total_pages:
            page = total_pages - 1

        reports = await get_reports(
            status=db_status,
            limit=PAGE_SIZE,
            offset=page * PAGE_SIZE
        )

        if not reports:
            text = (
                f"{title}\n\n"
                "Обращений в этой категории пока нет."
            )
        else:
            text = (
                f"<b>{title}</b>\n\n"
                f"Найдено обращений: {total}\n"
                f"Страница: {page + 1} из {total_pages}\n\n"
                "Выберите обращение:"
            )

        await callback.message.edit_text(
            text,
            reply_markup=get_admin_reports_keyboard(
                reports,
                status,
                page,
                total_pages
            ),
            parse_mode="HTML"
        )

    except Exception:
        logger.exception("Ошибка загрузки списка обращений")
        await callback.answer(
            "Не удалось загрузить обращения.",
            show_alert=True
        )
        return

    await callback.answer()


@router.callback_query(F.data.startswith("admin:report:"))
async def admin_open_report(callback: CallbackQuery):
    if not is_admin(callback.from_user.id):
        await callback.answer("⛔ Нет доступа.", show_alert=True)
        return

    try:
        (
            _,
            _,
            report_id_text,
            filter_status,
            page_text
        ) = callback.data.split(":")

        report_id = int(report_id_text)
        page = int(page_text)

        report = await get_report_by_id(report_id)

        if not report:
            await callback.answer(
                "Обращение не найдено.",
                show_alert=True
            )
            return

        await callback.message.edit_text(
            format_report(report),
            reply_markup=get_admin_report_keyboard(
                report_id,
                report["status"],
                page,
                filter_status
            ),
            parse_mode="HTML"
        )

    except Exception:
        logger.exception("Ошибка открытия обращения")
        await callback.answer(
            "Не удалось открыть обращение.",
            show_alert=True
        )
        return

    await callback.answer()


@router.callback_query(F.data.startswith("admin:set:"))
async def admin_change_report_status(callback: CallbackQuery):
    if not is_admin(callback.from_user.id):
        await callback.answer("⛔ Нет доступа.", show_alert=True)
        return

    try:
        (
            _,
            _,
            report_id_text,
            new_status,
            filter_status,
            page_text
        ) = callback.data.split(":")

        report_id = int(report_id_text)
        page = int(page_text)

        if new_status not in STATUS_NAMES:
            await callback.answer(
                "Неизвестный статус.",
                show_alert=True
            )
            return

        updated = await update_report_status(
            report_id=report_id,
            new_status=new_status
        )

        if not updated:
            await callback.answer(
                "Обращение не найдено.",
                show_alert=True
            )
            return

        report = await get_report_by_id(report_id)

        if not report:
            await callback.answer(
                "Не удалось получить обращение.",
                show_alert=True
            )
            return

        await callback.message.edit_text(
            format_report(report),
            reply_markup=get_admin_report_keyboard(
                report_id,
                report["status"],
                page,
                filter_status
            ),
            parse_mode="HTML"
        )

        await callback.answer(
            f"Статус изменён: {get_status_name(new_status)}",
            show_alert=True
        )

    except Exception:
        logger.exception("Ошибка изменения статуса обращения")
        await callback.answer(
            "Не удалось изменить статус.",
            show_alert=True
        )


# ==========================================
# УПРАВЛЕНИЕ ПУНКТАМИ
# ==========================================

def get_active_filter(status):
    filters = {
        "all": None,
        "active": True,
        "inactive": False,
    }

    return filters.get(status)


@router.callback_query(F.data == "admin:points:menu")
async def admin_points_menu(
    callback: CallbackQuery,
    state: FSMContext
):
    if not is_admin(callback.from_user.id):
        await callback.answer("⛔ Нет доступа.", show_alert=True)
        return

    await state.clear()

    try:
        await callback.message.edit_text(
            "♻️ <b>Управление пунктами приёма</b>\n\n"
            "Выберите нужный раздел:",
            reply_markup=get_admin_points_menu_keyboard(),
            parse_mode="HTML"
        )

    except Exception:
        logger.exception("Ошибка открытия управления пунктами")
        await callback.answer(
            "Не удалось открыть раздел.",
            show_alert=True
        )
        return

    await callback.answer()




# ==========================================
# ФИЛЬТРАЦИЯ ПУНКТОВ ПО ОКРУГУ И РАЙОНУ
# ==========================================

@router.callback_query(F.data == "admin:points:area")
async def admin_points_area(callback: CallbackQuery, state: FSMContext):
    if not is_admin(callback.from_user.id):
        await callback.answer("⛔ Нет доступа.", show_alert=True)
        return

    await state.clear()

    try:
        admin_districts = await get_admin_districts()

        if not admin_districts:
            await callback.answer(
                "Административные округа не найдены.",
                show_alert=True
            )
            return

        await callback.message.edit_text(
            "🏙 <b>Выберите административный округ</b>",
            reply_markup=get_admin_points_area_keyboard(admin_districts),
            parse_mode="HTML"
        )

        await callback.answer()

    except Exception:
        logger.exception("Ошибка загрузки административных округов")
        await callback.answer(
            "Не удалось загрузить округа.",
            show_alert=True
        )


@router.callback_query(F.data.startswith("admin:points:area:admin:"))
async def admin_points_area_districts(callback: CallbackQuery):
    if not is_admin(callback.from_user.id):
        await callback.answer("⛔ Нет доступа.", show_alert=True)
        return

    try:
        admin_district_id = int(callback.data.split(":")[-1])

        districts = await get_districts_by_admin(admin_district_id)

        if not districts:
            await callback.answer(
                "В этом округе пока нет районов.",
                show_alert=True
            )
            return

        await callback.message.edit_text(
            "🏘 <b>Выберите район</b>",
            reply_markup=get_admin_points_district_keyboard(districts),
            parse_mode="HTML"
        )

        await callback.answer()

    except Exception:
        logger.exception("Ошибка загрузки районов округа")
        await callback.answer(
            "Не удалось загрузить районы.",
            show_alert=True
        )


@router.callback_query(F.data.startswith("admin:points:area:district:"))
async def admin_points_area_show(callback: CallbackQuery):
    if not is_admin(callback.from_user.id):
        await callback.answer("⛔ Нет доступа.", show_alert=True)
        return

    try:
        district_id = int(callback.data.split(":")[-1])

        total = await get_points_count(
            district_id=district_id
        )

        total_pages = max(
            1,
            (total + POINTS_PAGE_SIZE - 1) // POINTS_PAGE_SIZE
        )

        points = await get_points(
            district_id=district_id,
            limit=POINTS_PAGE_SIZE,
            offset=0
        )

        text = (
            "🏘 <b>Пункты выбранного района</b>\n\n"
            f"Найдено пунктов: {total}\n"
            f"Страница: 1 из {total_pages}\n\n"
        )

        text += (
            "Выберите пункт:"
            if points
            else "В этом районе пока нет пунктов."
        )

        await callback.message.edit_text(
            text,
            reply_markup=get_admin_points_keyboard(
                points,
                f"district_{district_id}",
                0,
                total_pages
            ),
            parse_mode="HTML"
        )

        await callback.answer()

    except Exception:
        logger.exception("Ошибка загрузки пунктов района")
        await callback.answer(
            "Не удалось загрузить пункты района.",
            show_alert=True
        )


# ==========================================
# СПИСОК ПУНКТОВ
# ==========================================

@router.callback_query(F.data.startswith("admin:points:list:"))
async def admin_points_list(
    callback: CallbackQuery,
    state: FSMContext
):
    if not is_admin(callback.from_user.id):
        await callback.answer("⛔ Нет доступа.", show_alert=True)
        return

    try:
        _, _, _, status, page_text = callback.data.split(":")

        page = max(0, int(page_text))

        allowed_statuses = (
            "all",
            "active",
            "inactive",
            "search"
        )

        district_id = None
        search_query = None

        if status.startswith("district_"):
            district_id = int(status.split("_", 1)[1])
            active_only = None
            title = "🏘 Пункты выбранного района"

        elif status == "search":
            data = await state.get_data()
            search_query = data.get("points_search")

            if not search_query:
                await callback.answer(
                    "Поисковый запрос потерян. Начните поиск заново.",
                    show_alert=True
                )
                return

            active_only = None
            title = "🔎 Результаты поиска"

        elif status in allowed_statuses:
            active_only = get_active_filter(status)
            await state.clear()

            titles = {
                "all": "📋 Все пункты",
                "active": "🟢 Активные пункты",
                "inactive": "⚪ Неактивные пункты",
            }

            title = titles[status]

        else:
            await callback.answer(
                "Неизвестный фильтр.",
                show_alert=True
            )
            return

        total = await get_points_count(
            active_only=active_only,
            search=search_query,
            district_id=district_id
        )

        total_pages = max(
            1,
            (total + POINTS_PAGE_SIZE - 1) // POINTS_PAGE_SIZE
        )

        if page >= total_pages:
            page = total_pages - 1

        points = await get_points(
            active_only=active_only,
            search=search_query,
            district_id=district_id,
            limit=POINTS_PAGE_SIZE,
            offset=page * POINTS_PAGE_SIZE
        )

        if points:
            text = (
                f"<b>{title}</b>\n\n"
                f"Найдено пунктов: {total}\n"
                f"Страница: {page + 1} из {total_pages}\n\n"
            )

            if search_query:
                text += f"Запрос: {escape(search_query)}\n\n"

            text += "Выберите пункт:"

        else:
            text = (
                f"<b>{title}</b>\n\n"
                "В этой категории пока нет пунктов."
            )

            if search_query:
                text += f"\n\nЗапрос: {escape(search_query)}"

        await callback.message.edit_text(
            text,
            reply_markup=get_admin_points_keyboard(
                points,
                status,
                page,
                total_pages
            ),
            parse_mode="HTML"
        )

    except Exception:
        logger.exception("Ошибка загрузки списка пунктов")
        await callback.answer(
            "Не удалось загрузить пункты.",
            show_alert=True
        )
        return

    await callback.answer()



# ==========================================
# ОТКРЫТИЕ КАРТОЧКИ ПУНКТА
# ==========================================

@router.callback_query(F.data.startswith("admin:points:item:"))
async def admin_open_point(callback: CallbackQuery):
    if not is_admin(callback.from_user.id):
        await callback.answer("⛔ Нет доступа.", show_alert=True)
        return

    try:
        (
            _,
            _,
            _,
            point_id_text,
            status,
            page_text
        ) = callback.data.split(":")

        point_id = int(point_id_text)
        page = int(page_text)

        point = await get_point_by_id(point_id)

        if not point:
            await callback.answer(
                "Пункт не найден.",
                show_alert=True
            )
            return

        await callback.message.edit_text(
            format_admin_point(point),
            reply_markup=get_admin_point_keyboard(
                point_id,
                point["is_active"],
                status,
                page
            ),
            parse_mode="HTML"
        )

    except Exception:
        logger.exception("Ошибка открытия карточки пункта")
        await callback.answer(
            "Не удалось открыть пункт.",
            show_alert=True
        )
        return

    await callback.answer()


# ==========================================
# АКТИВАЦИЯ И ДЕАКТИВАЦИЯ
# ==========================================

@router.callback_query(F.data.startswith("admin:points:toggle:"))
async def admin_toggle_point(callback: CallbackQuery):
    if not is_admin(callback.from_user.id):
        await callback.answer("⛔ Нет доступа.", show_alert=True)
        return

    try:
        (
            _,
            _,
            _,
            point_id_text,
            active_text,
            status,
            page_text
        ) = callback.data.split(":")

        point_id = int(point_id_text)
        page = int(page_text)

        if active_text not in ("0", "1"):
            await callback.answer(
                "Неизвестное действие.",
                show_alert=True
            )
            return

        is_active = active_text == "1"

        updated = await set_point_active(
            point_id,
            is_active
        )

        if not updated:
            await callback.answer(
                "Пункт не найден.",
                show_alert=True
            )
            return

        point = await get_point_by_id(point_id)

        if not point:
            await callback.answer(
                "Не удалось загрузить пункт.",
                show_alert=True
            )
            return

        await callback.message.edit_text(
            format_admin_point(point),
            reply_markup=get_admin_point_keyboard(
                point_id,
                point["is_active"],
                status,
                page
            ),
            parse_mode="HTML"
        )

        message = (
            "Пункт активирован."
            if is_active
            else "Пункт деактивирован."
        )

        await callback.answer(message, show_alert=True)

    except Exception:
        logger.exception("Ошибка изменения активности пункта")
        await callback.answer(
            "Не удалось изменить состояние пункта.",
            show_alert=True
        )


# ==========================================
# ПОИСК ПУНКТОВ
# ==========================================

@router.callback_query(F.data == "admin:points:search")
async def admin_start_points_search(
    callback: CallbackQuery,
    state: FSMContext
):
    if not is_admin(callback.from_user.id):
        await callback.answer("⛔ Нет доступа.", show_alert=True)
        return

    await state.set_state(AdminPointSearch.waiting_for_query)
    await state.update_data(points_search=None)

    await callback.message.edit_text(
        "🔎 <b>Поиск пунктов приёма</b>\n\n"
        "Введите название пункта или его адрес.\n\n"
        "Например: проспект Мира или Бибирево.\n\n"
        "Для отмены отправьте /cancel.",
        parse_mode="HTML"
    )

    await callback.answer()


@router.message(
    AdminPointSearch.waiting_for_query,
    Command("cancel")
)
async def admin_cancel_points_search(
    message: Message,
    state: FSMContext
):
    if not message.from_user or not is_admin(message.from_user.id):
        await state.clear()
        return

    await state.clear()

    await message.answer(
        "Поиск отменён.",
        reply_markup=get_admin_points_menu_keyboard()
    )


@router.message(
    AdminPointSearch.waiting_for_query,
    F.text
)
async def admin_process_points_search(
    message: Message,
    state: FSMContext
):
    if not message.from_user or not is_admin(message.from_user.id):
        await state.clear()
        return

    search_query = message.text.strip()

    if len(search_query) < 2:
        await message.answer(
            "Введите хотя бы два символа для поиска."
        )
        return

    await state.update_data(points_search=search_query)

    try:
        total = await get_points_count(search=search_query)

        points = await get_points(
            search=search_query,
            limit=POINTS_PAGE_SIZE,
            offset=0
        )

        total_pages = max(
            1,
            (total + POINTS_PAGE_SIZE - 1) // POINTS_PAGE_SIZE
        )

        if points:
            text = (
                "🔎 <b>Результаты поиска</b>\n\n"
                f"Запрос: {escape(search_query)}\n"
                f"Найдено пунктов: {total}\n"
                f"Страница: 1 из {total_pages}\n\n"
                "Выберите нужный пункт:"
            )
        else:
            text = (
                "🔎 <b>Результаты поиска</b>\n\n"
                f"Запрос: {escape(search_query)}\n\n"
                "Ничего не найдено."
            )

        await message.answer(
            text,
            reply_markup=get_admin_points_keyboard(
                points,
                "search",
                0,
                total_pages
            ),
            parse_mode="HTML"
        )

    except Exception:
        logger.exception("Ошибка поиска пунктов")
        await message.answer(
            "Не удалось выполнить поиск. Попробуйте ещё раз."
        )


# ==========================================
# ДОБАВЛЕНИЕ НОВОГО ПУНКТА
# ==========================================

@router.callback_query(F.data == "admin:points:add")
async def admin_start_add_point(
    callback: CallbackQuery,
    state: FSMContext
):
    if not is_admin(callback.from_user.id):
        await callback.answer("⛔ Нет доступа.", show_alert=True)
        return

    await state.clear()
    await state.update_data(
        flow="add",
        category_ids=[]
    )

    await state.set_state(AdminPointAdd.waiting_for_name)

    await callback.message.edit_text(
        "➕ <b>Добавление нового пункта</b>\n\n"
        "Введите название пункта приёма.\n\n"
        "Если у пункта нет отдельного названия, нажмите "
        "«Пропустить» — тогда в качестве названия будет "
        "использован адрес.",
        reply_markup=get_admin_skip_keyboard(),
        parse_mode="HTML"
    )

    await callback.answer()


# Название пункта

@router.message(AdminPointAdd.waiting_for_name, F.text)
async def admin_add_point_name(
    message: Message,
    state: FSMContext
):
    if not message.from_user or not is_admin(message.from_user.id):
        await state.clear()
        return

    name = message.text.strip()

    if len(name) > 200:
        await message.answer("Название слишком длинное. Максимум 200 символов.")
        return

    await state.update_data(name=name)

    await state.set_state(AdminPointAdd.waiting_for_address)

    await message.answer(
        "📍 <b>Введите адрес пункта.</b>\n\n"
        "Адрес обязателен.",
        parse_mode="HTML"
    )


# Адрес пункта

@router.message(AdminPointAdd.waiting_for_address, F.text)
async def admin_add_point_address(
    message: Message,
    state: FSMContext
):
    if not message.from_user or not is_admin(message.from_user.id):
        await state.clear()
        return

    address = message.text.strip()

    if len(address) < 3 or len(address) > 500:
        await message.answer(
            "Проверьте адрес. Его длина должна быть от 3 до 500 символов."
        )
        return

    await state.update_data(address=address)

    admin_districts = await get_admin_districts()

    await state.set_state(AdminPointAdd.choosing_admin_district)

    await message.answer(
        "🏙 <b>Выберите административный округ.</b>",
        reply_markup=get_admin_districts_keyboard(admin_districts),
        parse_mode="HTML"
    )


# Выбор административного округа

@router.callback_query(
    AdminPointAdd.choosing_admin_district,
    F.data.startswith("admin:points:add:admin:")
)
async def admin_add_choose_admin_district(
    callback: CallbackQuery,
    state: FSMContext
):
    if not is_admin(callback.from_user.id):
        await callback.answer("⛔ Нет доступа.", show_alert=True)
        return

    try:
        admin_id = int(callback.data.rsplit(":", 1)[1])

        admin_districts = await get_admin_districts()
        selected = next(
            (item for item in admin_districts if item["id"] == admin_id),
            None
        )

        if not selected:
            await callback.answer("Округ не найден.", show_alert=True)
            return

        districts = await get_districts_by_admin(admin_id)

        if not districts:
            await callback.answer(
                "В этом округе пока нет районов.",
                show_alert=True
            )
            return

        await state.update_data(
            administrative_district_id=admin_id,
            admin_district_name=selected["name"]
        )

        await state.set_state(AdminPointAdd.choosing_district)

        await callback.message.edit_text(
            f"🏙 Округ: <b>{escape(selected['name'])}</b>\n\n"
            "Теперь выберите район:",
            reply_markup=get_admin_districts_list_keyboard(districts),
            parse_mode="HTML"
        )

    except Exception:
        logger.exception("Ошибка выбора административного округа")
        await callback.answer("Не удалось выбрать округ.", show_alert=True)
        return

    await callback.answer()


# Возврат к выбору округа при добавлении

@router.callback_query(
    AdminPointAdd.choosing_district,
    F.data == "admin:points:add:back:admin"
)
async def admin_add_back_to_admin_districts(
    callback: CallbackQuery
):
    if not is_admin(callback.from_user.id):
        await callback.answer("⛔ Нет доступа.", show_alert=True)
        return

    admin_districts = await get_admin_districts()

    await callback.message.edit_text(
        "🏙 <b>Выберите административный округ.</b>",
        reply_markup=get_admin_districts_keyboard(admin_districts),
        parse_mode="HTML"
    )

    await callback.answer()


# Выбор района при добавлении

@router.callback_query(
    AdminPointAdd.choosing_district,
    F.data.startswith("admin:points:add:district:")
)
async def admin_add_choose_district(
    callback: CallbackQuery,
    state: FSMContext
):
    if not is_admin(callback.from_user.id):
        await callback.answer("⛔ Нет доступа.", show_alert=True)
        return

    try:
        district_id = int(callback.data.rsplit(":", 1)[1])
        data = await state.get_data()

        districts = await get_districts_by_admin(
            data["administrative_district_id"]
        )

        selected = next(
            (item for item in districts if item["id"] == district_id),
            None
        )

        if not selected:
            await callback.answer(
                "Район не относится к выбранному округу.",
                show_alert=True
            )
            return

        await state.update_data(
            district_id=district_id,
            district_name=selected["name"]
        )

        await state.set_state(AdminPointAdd.choosing_categories)

        categories = await get_all_categories()

        await callback.message.edit_text(
            "♻️ <b>Выберите категории</b>\n\n"
            "Можно выбрать несколько вариантов.\n"
            "После выбора нажмите «Продолжить».",
            reply_markup=get_admin_categories_keyboard(
                categories,
                []
            ),
            parse_mode="HTML"
        )

    except Exception:
        logger.exception("Ошибка выбора района")
        await callback.answer("Не удалось выбрать район.", show_alert=True)
        return

    await callback.answer()


# Переключение категорий при добавлении

@router.callback_query(
    AdminPointAdd.choosing_categories,
    F.data.startswith("admin:points:add:category:")
)
async def admin_add_toggle_category(
    callback: CallbackQuery,
    state: FSMContext
):
    if not is_admin(callback.from_user.id):
        await callback.answer("⛔ Нет доступа.", show_alert=True)
        return

    try:
        category_id = int(callback.data.rsplit(":", 1)[1])

        data = await state.get_data()
        selected_ids = data.get("category_ids", [])

        if category_id in selected_ids:
            selected_ids.remove(category_id)
        else:
            selected_ids.append(category_id)

        await state.update_data(category_ids=selected_ids)

        categories = await get_all_categories()

        await callback.message.edit_reply_markup(
            reply_markup=get_admin_categories_keyboard(
                categories,
                selected_ids
            )
        )

    except Exception:
        logger.exception("Ошибка выбора категории")
        await callback.answer("Не удалось изменить выбор.", show_alert=True)
        return

    await callback.answer()


# Завершение выбора категорий при добавлении

@router.callback_query(
    AdminPointAdd.choosing_categories,
    F.data == "admin:points:add:categories:done"
)
async def admin_add_categories_done(
    callback: CallbackQuery,
    state: FSMContext
):
    if not is_admin(callback.from_user.id):
        await callback.answer("⛔ Нет доступа.", show_alert=True)
        return

    data = await state.get_data()

    if not data.get("category_ids"):
        await callback.answer(
            "Выберите хотя бы одну категорию.",
            show_alert=True
        )
        return

    await state.set_state(AdminPointAdd.waiting_for_working_hours)

    await callback.message.edit_text(
        "🕒 <b>Введите график работы.</b>\n\n"
        "Например: ежедневно с 09:00 до 21:00.\n"
        "Если график неизвестен, нажмите «Пропустить».",
        reply_markup=get_admin_skip_keyboard(),
        parse_mode="HTML"
    )

    await callback.answer()


# График работы

@router.message(AdminPointAdd.waiting_for_working_hours, F.text)
async def admin_add_point_working_hours(
    message: Message,
    state: FSMContext
):
    if not message.from_user or not is_admin(message.from_user.id):
        await state.clear()
        return

    working_hours = message.text.strip()

    if len(working_hours) > 300:
        await message.answer("График работы слишком длинный.")
        return

    await state.update_data(working_hours=working_hours)

    await state.set_state(AdminPointAdd.waiting_for_description)

    await message.answer(
        "📝 <b>Введите описание пункта.</b>\n\n"
        "Можно указать условия приёма, особенности или дополнительную информацию.\n"
        "Если описание не требуется, нажмите «Пропустить».",
        reply_markup=get_admin_skip_keyboard(),
        parse_mode="HTML"
    )


# Описание

@router.message(AdminPointAdd.waiting_for_description, F.text)
async def admin_add_point_description(
    message: Message,
    state: FSMContext
):
    if not message.from_user or not is_admin(message.from_user.id):
        await state.clear()
        return

    description = message.text.strip()

    if len(description) > 1000:
        await message.answer("Описание слишком длинное. Максимум 1000 символов.")
        return

    await state.update_data(description=description)

    await show_add_confirmation(message, state)


async def show_add_confirmation(
    message: Message,
    state: FSMContext
):
    data = await state.get_data()

    categories = await get_all_categories()
    selected_ids = set(data.get("category_ids", []))

    category_names = [
        category["name"]
        for category in categories
        if category["id"] in selected_ids
    ]

    await state.update_data(
        category_names=", ".join(category_names)
    )

    data = await state.get_data()

    await state.set_state(AdminPointAdd.confirming)

    await message.answer(
        format_point_summary(data),
        reply_markup=get_admin_point_confirm_keyboard(),
        parse_mode="HTML"
    )


# Пропуск необязательных полей

@router.callback_query(
    F.data == "admin:points:add:skip"
)
async def admin_add_skip_field(
    callback: CallbackQuery,
    state: FSMContext
):
    if not is_admin(callback.from_user.id):
        await callback.answer("⛔ Нет доступа.", show_alert=True)
        return

    current_state = await state.get_state()

    if current_state == AdminPointAdd.waiting_for_name.state:
        await state.update_data(name=None)
        await state.set_state(AdminPointAdd.waiting_for_address)

        await callback.message.edit_text(
            "📍 <b>Введите адрес пункта.</b>\n\n"
            "Адрес обязателен.",
            parse_mode="HTML"
        )

    elif current_state == AdminPointAdd.waiting_for_working_hours.state:
        await state.update_data(working_hours=None)
        await state.set_state(AdminPointAdd.waiting_for_description)

        await callback.message.edit_text(
            "📝 <b>Введите описание пункта.</b>\n\n"
            "Если описание не требуется, нажмите «Пропустить».",
            reply_markup=get_admin_skip_keyboard(),
            parse_mode="HTML"
        )

    elif current_state == AdminPointAdd.waiting_for_description.state:
        await state.update_data(description=None)
        await show_add_confirmation(callback.message, state)

    else:
        await callback.answer("Сейчас пропустить поле нельзя.", show_alert=True)
        return

    await callback.answer()


# Подтверждение и сохранение нового пункта

@router.callback_query(
    AdminPointAdd.confirming,
    F.data == "admin:points:add:confirm"
)
async def admin_confirm_add_point(
    callback: CallbackQuery,
    state: FSMContext
):
    if not is_admin(callback.from_user.id):
        await callback.answer("⛔ Нет доступа.", show_alert=True)
        return

    data = await state.get_data()

    try:
        point_id = await add_point(
            name=data.get("name"),
            address=data["address"],
            district_id=data["district_id"],
            category_ids=data["category_ids"],
            working_hours=data.get("working_hours"),
            description=data.get("description")
        )

        await state.clear()

        await callback.message.edit_text(
            "✅ <b>Пункт успешно добавлен!</b>\n\n"
            f"Номер нового пункта: №{point_id}\n"
            "Статус проверки: не проверен.\n"
            "Пункт активен.",
            parse_mode="HTML"
        )

    except Exception:
        logger.exception("Ошибка добавления пункта")
        await callback.answer(
            "Не удалось сохранить пункт. Проверьте данные и журнал ошибок.",
            show_alert=True
        )
        return

    await callback.answer("Пункт сохранён.")


# Отмена добавления

@router.callback_query(F.data == "admin:points:add:cancel")
async def admin_cancel_add_point(
    callback: CallbackQuery,
    state: FSMContext
):
    if not is_admin(callback.from_user.id):
        await callback.answer("⛔ Нет доступа.", show_alert=True)
        return

    await state.clear()

    await callback.message.edit_text(
        "Добавление пункта отменено.",
        reply_markup=get_admin_points_menu_keyboard()
    )

    await callback.answer()


# ==========================================
# РЕДАКТИРОВАНИЕ ПУНКТА
# ==========================================

@router.callback_query(
    F.data.regexp(r"^admin:points:edit:\d+$")
)

async def admin_edit_point_menu(
    callback: CallbackQuery,
    state: FSMContext
):
    if not is_admin(callback.from_user.id):
        await callback.answer("⛔ Нет доступа.", show_alert=True)
        return

    # Эти callback обрабатываются отдельными обработчиками ниже.
    # Здесь открывается только главное меню редактирования.
    parts = callback.data.split(":")

    if len(parts) != 4 or parts[3] == "field":
        await callback.answer()
        return

    if parts[3] in ("back", "admin", "district", "categories"):
        await callback.answer()
        return

    try:
        point_id = int(parts[3])
        point = await get_point_by_id(point_id)

        if not point:
            await callback.answer("Пункт не найден.", show_alert=True)
            return

        await state.clear()
        await state.update_data(
            point_id=point_id,
            flow="edit"
        )

        await callback.message.edit_text(
            format_admin_point(point)
            + "\n\n<b>Выберите, что хотите изменить:</b>",
            reply_markup=get_admin_point_edit_keyboard(point_id),
            parse_mode="HTML"
        )

    except Exception:
        logger.exception("Ошибка открытия меню редактирования")
        await callback.answer(
            "Не удалось открыть редактирование.",
            show_alert=True
        )
        return

    await callback.answer()


# Возврат из редактирования к карточке пункта

@router.callback_query(F.data.startswith("admin:points:edit:back:"))
async def admin_edit_back_to_point(
    callback: CallbackQuery,
    state: FSMContext
):
    if not is_admin(callback.from_user.id):
        await callback.answer("⛔ Нет доступа.", show_alert=True)
        return

    point_id = int(callback.data.rsplit(":", 1)[1])

    await state.clear()

    point = await get_point_by_id(point_id)

    if not point:
        await callback.answer("Пункт не найден.", show_alert=True)
        return

    await callback.message.edit_text(
        format_admin_point(point),
        reply_markup=get_admin_point_keyboard(
            point_id,
            point["is_active"],
            "all",
            0
        ),
        parse_mode="HTML"
    )

    await callback.answer()


# Выбор текстового поля для редактирования

@router.callback_query(
    F.data.startswith("admin:points:edit:field:")
)
async def admin_edit_text_field_start(
    callback: CallbackQuery,
    state: FSMContext
):
    if not is_admin(callback.from_user.id):
        await callback.answer("⛔ Нет доступа.", show_alert=True)
        return

    try:
        _, _, _, _, point_id_text, field = callback.data.split(":")

        point_id = int(point_id_text)

        field_prompts = {
            "name": "Введите новое название пункта.",
            "address": "Введите новый адрес пункта.",
            "working_hours": (
                "Введите новый график работы.\n"
                "Чтобы очистить поле, отправьте команду /clear."
            ),
            "description": (
                "Введите новое описание.\n"
                "Чтобы очистить поле, отправьте команду /clear."
            )
        }

        if field not in field_prompts:
            await callback.answer("Неизвестное поле.", show_alert=True)
            return

        await state.clear()
        await state.update_data(
            point_id=point_id,
            edit_field=field
        )

        await state.set_state(AdminPointEdit.waiting_for_value)

        await callback.message.edit_text(
            f"✏️ <b>Редактирование пункта №{point_id}</b>\n\n"
            f"{field_prompts[field]}\n\n"
            "Для отмены нажмите кнопку ниже.",
            reply_markup=get_admin_edit_cancel_keyboard(point_id),
            parse_mode="HTML"
        )

    except Exception:
        logger.exception("Ошибка начала редактирования поля")
        await callback.answer(
            "Не удалось начать редактирование.",
            show_alert=True
        )
        return

    await callback.answer()


# Сохранение нового значения текстового поля

@router.message(AdminPointEdit.waiting_for_value, F.text)
async def admin_edit_text_field_save(
    message: Message,
    state: FSMContext
):
    if not message.from_user or not is_admin(message.from_user.id):
        await state.clear()
        return

    data = await state.get_data()

    point_id = data["point_id"]
    field = data["edit_field"]
    value = message.text.strip()

    if value == "/clear":
        if field not in ("working_hours", "description"):
            await message.answer(
                "Это поле нельзя очистить такой командой."
            )
            return

        value = None

    else:
        limits = {
            "name": 200,
            "address": 500,
            "working_hours": 300,
            "description": 1000
        }

        if not value:
            await message.answer("Поле не должно быть пустым.")
            return

        if len(value) > limits[field]:
            await message.answer(
                f"Слишком длинное значение. Максимум {limits[field]} символов."
            )
            return

    try:
        updated = await update_point_field(
            point_id=point_id,
            field=field,
            value=value
        )

        if not updated:
            await message.answer("Пункт не найден.")
            await state.clear()
            return

        await state.clear()

        await message.answer("✅ Данные пункта обновлены.")

        await show_point_card(message, point_id)

    except Exception:
        logger.exception("Ошибка сохранения поля пункта")
        await message.answer(
            "Не удалось изменить данные пункта."
        )


# Изменение административного округа

@router.callback_query(
    F.data.regexp(r"^admin:points:edit:admin:\d+$")
)
async def admin_edit_choose_admin_start(
    callback: CallbackQuery,
    state: FSMContext
):
    if not is_admin(callback.from_user.id):
        await callback.answer("⛔ Нет доступа.", show_alert=True)
        return

    point_id = int(callback.data.rsplit(":", 1)[1])

    await state.clear()
    await state.update_data(
        point_id=point_id,
        flow="edit"
    )
    await state.set_state(AdminPointEdit.choosing_admin_district)

    admin_districts = await get_admin_districts()

    await callback.message.edit_text(
        "🏙 <b>Выберите новый административный округ.</b>\n\n"
        "После этого потребуется выбрать район.",
        reply_markup=get_admin_districts_keyboard(
            admin_districts,
            callback_prefix=f"admin:points:edit:admin:{point_id}"
        ),
        parse_mode="HTML"
    )

    await callback.answer()


@router.callback_query(
    AdminPointEdit.choosing_admin_district,
    F.data.startswith("admin:points:edit:admin:")
)
async def admin_edit_choose_admin(
    callback: CallbackQuery,
    state: FSMContext
):
    if not is_admin(callback.from_user.id):
        await callback.answer("⛔ Нет доступа.", show_alert=True)
        return

    try:
        parts = callback.data.split(":")
        point_id = int(parts[4])
        admin_id = int(parts[5])

        admin_districts = await get_admin_districts()
        selected = next(
            (item for item in admin_districts if item["id"] == admin_id),
            None
        )

        if not selected:
            await callback.answer("Округ не найден.", show_alert=True)
            return

        districts = await get_districts_by_admin(admin_id)

        if not districts:
            await callback.answer(
                "В этом округе пока нет районов.",
                show_alert=True
            )
            return

        await state.update_data(
            point_id=point_id,
            administrative_district_id=admin_id,
            admin_district_name=selected["name"]
        )

        await state.set_state(AdminPointEdit.choosing_district)

        await callback.message.edit_text(
            f"🏙 Округ: <b>{escape(selected['name'])}</b>\n\n"
            "Выберите район:",
            reply_markup=get_admin_districts_list_keyboard(
    districts,
    callback_prefix=f"admin:points:edit:district:{point_id}",
    back_callback="admin:points:add:back:admin",
    cancel_callback=f"admin:points:edit:back:{point_id}"
),
            parse_mode="HTML"
        )

    except Exception:
        logger.exception("Ошибка выбора округа при редактировании")
        await callback.answer("Не удалось выбрать округ.", show_alert=True)
        return

    await callback.answer()


# Возврат к выбору округа при редактировании

@router.callback_query(
    AdminPointEdit.choosing_district,
    F.data == "admin:points:add:back:admin"
)
async def admin_edit_back_to_admin_districts(
    callback: CallbackQuery,
    state: FSMContext
):
    if not is_admin(callback.from_user.id):
        await callback.answer("⛔ Нет доступа.", show_alert=True)
        return

    data = await state.get_data()
    point_id = data["point_id"]

    admin_districts = await get_admin_districts()

    await state.set_state(AdminPointEdit.choosing_admin_district)

    await callback.message.edit_text(
        "🏙 <b>Выберите новый административный округ.</b>",
        reply_markup=get_admin_districts_keyboard(
            admin_districts,
            callback_prefix=f"admin:points:edit:admin:{point_id}"
        ),
        parse_mode="HTML"
    )

    await callback.answer()


# Выбор района при редактировании

@router.callback_query(
    AdminPointEdit.choosing_district,
    F.data.startswith("admin:points:edit:district:")
)
async def admin_edit_choose_district(
    callback: CallbackQuery,
    state: FSMContext
):
    if not is_admin(callback.from_user.id):
        await callback.answer("⛔ Нет доступа.", show_alert=True)
        return

    try:
        parts = callback.data.split(":")
        point_id = int(parts[4])
        district_id = int(parts[5])

        data = await state.get_data()

        districts = await get_districts_by_admin(
            data["administrative_district_id"]
        )

        selected = next(
            (item for item in districts if item["id"] == district_id),
            None
        )

        if not selected:
            await callback.answer(
                "Район не относится к выбранному округу.",
                show_alert=True
            )
            return

        updated = await update_point_field(
            point_id,
            "district_id",
            district_id
        )

        if not updated:
            await callback.answer("Пункт не найден.", show_alert=True)
            return

        await state.clear()

        point = await get_point_by_id(point_id)

        await callback.message.edit_text(
            "✅ Район пункта обновлён.\n\n"
            + format_admin_point(point),
            reply_markup=get_admin_point_keyboard(
                point_id,
                point["is_active"],
                "all",
                0
            ),
            parse_mode="HTML"
        )

    except Exception:
        logger.exception("Ошибка изменения района")
        await callback.answer("Не удалось изменить район.", show_alert=True)
        return

    await callback.answer()


# Изменение категорий

@router.callback_query(
    F.data.startswith("admin:points:edit:categories:")
)
async def admin_edit_categories_start(
    callback: CallbackQuery,
    state: FSMContext
):
    if not is_admin(callback.from_user.id):
        await callback.answer("⛔ Нет доступа.", show_alert=True)
        return

    point_id = int(callback.data.rsplit(":", 1)[1])

    categories = await get_all_categories()
    selected_ids = await get_point_category_ids(point_id)

    await state.clear()
    await state.update_data(
        point_id=point_id,
        category_ids=selected_ids,
        flow="edit"
    )

    await state.set_state(AdminPointEdit.choosing_categories)

    await callback.message.edit_text(
        "♻️ <b>Изменение категорий</b>\n\n"
        "Отметьте необходимые категории.\n"
        "Нажмите «Продолжить», когда закончите.",
        reply_markup=get_admin_categories_keyboard(
            categories,
            selected_ids,
            callback_prefix=f"admin:points:edit:category:{point_id}"
        ),
        parse_mode="HTML"
    )

    await callback.answer()


# Переключение категории при редактировании

@router.callback_query(
    AdminPointEdit.choosing_categories,
    F.data.startswith("admin:points:edit:category:")
)
async def admin_edit_toggle_category(
    callback: CallbackQuery,
    state: FSMContext
):
    if not is_admin(callback.from_user.id):
        await callback.answer("⛔ Нет доступа.", show_alert=True)
        return

    try:
        parts = callback.data.split(":")
        category_id = int(parts[5])

        data = await state.get_data()
        selected_ids = data.get("category_ids", [])

        if category_id in selected_ids:
            selected_ids.remove(category_id)
        else:
            selected_ids.append(category_id)

        await state.update_data(category_ids=selected_ids)

        categories = await get_all_categories()

        await callback.message.edit_reply_markup(
            reply_markup=get_admin_categories_keyboard(
                categories,
                selected_ids,
                callback_prefix=f"admin:points:edit:category:{data['point_id']}"
            )
        )

    except Exception:
        logger.exception("Ошибка переключения категории")
        await callback.answer("Не удалось изменить выбор.", show_alert=True)
        return

    await callback.answer()


# Сохранение категорий при редактировании

@router.callback_query(
    AdminPointEdit.choosing_categories,
    F.data == "admin:points:add:categories:done"
)
async def admin_edit_categories_done(
    callback: CallbackQuery,
    state: FSMContext
):
    if not is_admin(callback.from_user.id):
        await callback.answer("⛔ Нет доступа.", show_alert=True)
        return

    data = await state.get_data()
    selected_ids = data.get("category_ids", [])
    point_id = data["point_id"]

    if not selected_ids:
        await callback.answer(
            "Выберите хотя бы одну категорию.",
            show_alert=True
        )
        return

    try:
        await update_point_categories(
            point_id,
            selected_ids
        )

        await state.clear()

        point = await get_point_by_id(point_id)

        await callback.message.edit_text(
            "✅ Категории обновлены.\n\n"
            + format_admin_point(point),
            reply_markup=get_admin_point_keyboard(
                point_id,
                point["is_active"],
                "all",
                0
            ),
            parse_mode="HTML"
        )

    except Exception:
        logger.exception("Ошибка сохранения категорий")
        await callback.answer(
            "Не удалось сохранить категории.",
            show_alert=True
        )
        return

    await callback.answer("Категории обновлены.")


# ==========================================
# ОТМЕНА РЕДАКТИРОВАНИЯ
# ==========================================

@router.callback_query(
    F.data.regexp(r"^admin:points:edit:\d+$")
)
async def admin_edit_cancel_fallback(
    callback: CallbackQuery,
    state: FSMContext
):
    if not is_admin(callback.from_user.id):
        await callback.answer("⛔ Нет доступа.", show_alert=True)
        return

    # Этот обработчик является запасным для неизвестных callback.
    await callback.answer(
        "Это действие сейчас недоступно.",
        show_alert=True
    )


# ==========================================
# ОТМЕНА ТЕКСТОВОГО РЕДАКТИРОВАНИЯ
# ==========================================

@router.message(
    AdminPointEdit.waiting_for_value,
    Command("cancel")
)
async def admin_cancel_edit_value(
    message: Message,
    state: FSMContext
):
    if not message.from_user or not is_admin(message.from_user.id):
        await state.clear()
        return

    data = await state.get_data()
    point_id = data.get("point_id")

    await state.clear()

    await message.answer("Редактирование отменено.")

    if point_id:
        await show_point_card(message, point_id)


# ==========================================
# ОТМЕНА ТЕКУЩЕГО ПОИСКА
# ==========================================

@router.message(
    AdminPointSearch.waiting_for_query,
    Command("cancel")
)
async def admin_cancel_search_duplicate(
    message: Message,
    state: FSMContext
):
    # Запасной обработчик не требуется:
    # отмена поиска уже реализована выше.
    return
