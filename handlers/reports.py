
from html import escape
import logging

from aiogram import Router, F
from aiogram.types import (
    Message,
    CallbackQuery,
    InlineKeyboardMarkup,
    InlineKeyboardButton,
)
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.context import FSMContext

from config import settings

from services.catalog import (
    get_categories,
    get_districts,
    get_points_by_category_and_district,
)

from services.reports import (
    add_report,
    point_exists,
    get_point_report_details,
    REPORT_TYPES,
)

from keyboards.reports import get_report_reasons_keyboard


logger = logging.getLogger(__name__)

router = Router()


class ReportStates(StatesGroup):
    choosing_category = State()
    choosing_district = State()
    choosing_point = State()
    waiting_comment = State()


# -------------------------------------------------
# Вспомогательные клавиатуры
# -------------------------------------------------

def get_report_categories_keyboard(categories):
    buttons = []

    for category in categories:
        buttons.append([
            InlineKeyboardButton(
                text=category["name"],
                callback_data=f"report_category:{category['id']}"
            )
        ])

    return InlineKeyboardMarkup(inline_keyboard=buttons)


def get_report_districts_keyboard(districts):
    buttons = []

    for district in districts:
        buttons.append([
            InlineKeyboardButton(
                text=district["name"],
                callback_data=f"report_district:{district['id']}"
            )
        ])

    return InlineKeyboardMarkup(inline_keyboard=buttons)


def get_report_points_keyboard(points):
    buttons = []

    for point in points:
        title = point["name"] or point["address"]

        buttons.append([
            InlineKeyboardButton(
                text=title[:60],
                callback_data=f"report_point:{point['id']}"
            )
        ])

    return InlineKeyboardMarkup(inline_keyboard=buttons)


def get_skip_comment_keyboard(point_id: int):
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="Пропустить",
                    callback_data=f"report_skip:{point_id}"
                )
            ]
        ]
    )


# -------------------------------------------------
# Начало жалобы через главное меню
# -------------------------------------------------

@router.message(F.text == "⚠️ Сообщить о проблеме")
async def start_report(message: Message, state: FSMContext):
    await state.clear()

    try:
        categories = await get_categories()

        if not categories:
            await message.answer(
                "Сейчас список категорий недоступен. "
                "Попробуйте немного позже."
            )
            return

        await state.set_state(ReportStates.choosing_category)

        await message.answer(
            "Выберите категорию вторсырья, к которой относится пункт "
            "с проблемой:",
            reply_markup=get_report_categories_keyboard(categories)
        )

    except Exception:
        logger.exception("Ошибка при начале отправки жалобы")

        await state.clear()
        await message.answer(
            "Не удалось загрузить категории. Попробуйте немного позже."
        )


# -------------------------------------------------
# Выбор категории
# -------------------------------------------------

@router.callback_query(
    ReportStates.choosing_category,
    F.data.startswith("report_category:")
)
async def choose_report_category(
    callback: CallbackQuery,
    state: FSMContext
):
    try:
        category_id = int(callback.data.split(":")[1])

        districts = await get_districts()

        if not districts:
            await state.clear()
            await callback.message.edit_text(
                "Список районов пока недоступен. Попробуйте позже."
            )
            await callback.answer()
            return

        await state.update_data(category_id=category_id)
        await state.set_state(ReportStates.choosing_district)

        await callback.message.edit_text(
            "Теперь выберите район, в котором находится пункт:",
            reply_markup=get_report_districts_keyboard(districts)
        )

        await callback.answer()

    except Exception:
        logger.exception("Ошибка при выборе категории для жалобы")

        await state.clear()
        await callback.answer(
            "Не удалось обработать выбор. Начните заново.",
            show_alert=True
        )


# -------------------------------------------------
# Выбор района
# -------------------------------------------------

@router.callback_query(
    ReportStates.choosing_district,
    F.data.startswith("report_district:")
)
async def choose_report_district(
    callback: CallbackQuery,
    state: FSMContext
):
    try:
        district_id = int(callback.data.split(":")[1])

        data = await state.get_data()
        category_id = data.get("category_id")

        if not category_id:
            await state.clear()
            await callback.answer(
                "Не удалось определить категорию. Начните заново.",
                show_alert=True
            )
            return

        points = await get_points_by_category_and_district(
            category_id=category_id,
            district_id=district_id
        )

        if not points:
            await callback.message.edit_text(
                "В этом районе пока нет пунктов приёма для выбранной категории.\n\n"
                "Попробуйте выбрать другую категорию или район."
            )
            await state.clear()
            await callback.answer()
            return

        await state.set_state(ReportStates.choosing_point)

        await callback.message.edit_text(
            "Выберите пункт, о котором хотите сообщить:"
        )

        await callback.message.answer(
            "Найденные пункты:",
            reply_markup=get_report_points_keyboard(points)
        )

        await callback.answer()

    except Exception:
        logger.exception("Ошибка при выборе района для жалобы")

        await state.clear()
        await callback.answer(
            "Не удалось загрузить пункты. Попробуйте заново.",
            show_alert=True
        )


# -------------------------------------------------
# Выбор конкретного пункта
# -------------------------------------------------

@router.callback_query(
    ReportStates.choosing_point,
    F.data.startswith("report_point:")
)
async def choose_report_point(
    callback: CallbackQuery,
    state: FSMContext
):
    try:
        point_id = int(callback.data.split(":")[1])

        if not await point_exists(point_id):
            await state.clear()
            await callback.message.edit_text(
                "Этот пункт больше недоступен. Начните отправку жалобы заново."
            )
            await callback.answer()
            return

        await state.update_data(point_id=point_id)
        await state.set_state(ReportStates.waiting_comment)

        await callback.message.edit_text(
            "Выберите причину обращения:",
            reply_markup=get_report_reasons_keyboard(point_id)
        )

        await callback.answer()

    except Exception:
        logger.exception("Ошибка при выборе пункта для жалобы")

        await state.clear()
        await callback.answer(
            "Не удалось выбрать пункт. Попробуйте заново.",
            show_alert=True
        )


# -------------------------------------------------
# Жалоба напрямую из карточки пункта
# -------------------------------------------------

@router.callback_query(F.data.startswith("report_open:"))
async def open_report_from_point(
    callback: CallbackQuery,
    state: FSMContext
):
    try:
        point_id = int(callback.data.split(":")[1])

        if not await point_exists(point_id):
            await callback.answer(
                "Этот пункт больше недоступен.",
                show_alert=True
            )
            return

        await state.clear()
        await state.update_data(point_id=point_id)
        await state.set_state(ReportStates.waiting_comment)

        await callback.message.answer(
            "Выберите причину обращения:",
            reply_markup=get_report_reasons_keyboard(point_id)
        )

        await callback.answer()

    except Exception:
        logger.exception("Ошибка при открытии жалобы из карточки")

        await callback.answer(
            "Не удалось открыть форму жалобы.",
            show_alert=True
        )


# -------------------------------------------------
# Выбор причины жалобы
# -------------------------------------------------

@router.callback_query(
    ReportStates.waiting_comment,
    F.data.startswith("report:")
)
async def choose_report_reason(
    callback: CallbackQuery,
    state: FSMContext
):
    try:
        _, report_type, point_id_text = callback.data.split(":")

        point_id = int(point_id_text)

        if report_type not in REPORT_TYPES:
            await callback.answer(
                "Неизвестная причина обращения.",
                show_alert=True
            )
            return

        data = await state.get_data()
        saved_point_id = data.get("point_id")

        if saved_point_id != point_id:
            await callback.answer(
                "Пункт не совпадает с выбранным. Начните заново.",
                show_alert=True
            )
            return

        await state.update_data(report_type=report_type)

        await callback.message.answer(
            "Можете дополнительно описать проблему одним сообщением.\n\n"
            "Например: «Пункт закрыт уже несколько месяцев».\n\n"
            "Если комментарий не нужен, нажмите «Пропустить».",
            reply_markup=get_skip_comment_keyboard(point_id)
        )

        await callback.answer()

    except Exception:
        logger.exception("Ошибка при выборе причины жалобы")

        await callback.answer(
            "Не удалось обработать причину обращения.",
            show_alert=True
        )


# -------------------------------------------------
# Сохранение жалобы
# -------------------------------------------------

async def save_report(
    telegram_user_id: int,
    point_id: int,
    report_type: str,
    comment: str | None
):
    if report_type not in REPORT_TYPES:
        raise ValueError("Неизвестный тип жалобы.")

    if not await point_exists(point_id):
        raise ValueError("Пункт не существует или больше не активен.")

    report_id = await add_report(
        telegram_user_id=telegram_user_id,
        point_id=point_id,
        report_type=report_type,
        comment=comment
    )

    return report_id


# -------------------------------------------------
# Уведомление администратора о новой жалобе
# -------------------------------------------------

async def notify_admin_about_report(
    bot,
    report_id: int,
    telegram_user,
    point_id: int,
    report_type: str,
    comment: str | None
):
    """Отправляет администратору информацию о новой жалобе."""

    admin_chat_id = settings.admin_chat_id

    if not admin_chat_id:
        logger.warning(
            "ADMIN_CHAT_ID не указан. Жалоба №%s сохранена, "
            "но уведомление не отправлено.",
            report_id
        )
        return

    report_names = {
        "closed": "❌ Пункт закрыт",
        "wrong_address": "📍 Неверный адрес",
        "category_not_accepted": "♻️ Не принимают эту категорию",
        "comment": "💬 Другая проблема",
    }

    try:
        point = await get_point_report_details(point_id)

        if not point:
            logger.error(
                "Не удалось получить информацию о пункте для жалобы №%s",
                report_id
            )
            return

        username = (
            f"@{telegram_user.username}"
            if telegram_user.username
            else "Не указан"
        )

        full_name = escape(telegram_user.full_name or "Не указано")
        username = escape(username)
        safe_comment = escape(comment) if comment else "Не оставлен"

        point_name = escape(
            point["name"] or "Пункт приёма вторсырья"
        )
        address = escape(point["address"] or "Не указан")
        district = escape(point["district_name"] or "Не указан")
        administrative_district = escape(
    point["administrative_district_name"] or "Не указан"
)

        reason = report_names.get(
            report_type,
            "Неизвестная причина"
        )

        notification_text = (
            f"⚠️ <b>Новое обращение №{report_id}</b>\n\n"
            f"♻️ <b>Пункт:</b> {point_name}\n"
            f"📍 <b>Адрес:</b> {address}\n"
            f"🏙 <b>Район:</b> {district}\n\n"
            f"<b>Причина:</b> {reason}\n"
            f"💬 <b>Комментарий:</b> {safe_comment}\n\n"
            f"👤 <b>Отправитель:</b> {full_name}\n"
            f"🔗 <b>Username:</b> {username}\n"
            f"🆔 <b>Telegram ID:</b> {telegram_user.id}"
            f"🏙 <b>Административный округ:</b> {administrative_district}\n"
        )

        await bot.send_message(
            chat_id=admin_chat_id,
            text=notification_text,
            parse_mode="HTML"
        )

        logger.info(
            "Уведомление о жалобе №%s отправлено администратору.",
            report_id
        )

    except Exception:
        logger.exception(
            "Не удалось отправить уведомление о жалобе №%s",
            report_id
        )


# -------------------------------------------------
# Пользователь отправил комментарий
# -------------------------------------------------

@router.message(ReportStates.waiting_comment)
async def receive_report_comment(
    message: Message,
    state: FSMContext
):
    if not message.text:
        await message.answer(
            "Пожалуйста, отправьте комментарий обычным текстовым сообщением "
            "или нажмите «Пропустить»."
        )
        return

    comment = message.text.strip()

    if len(comment) > 1000:
        await message.answer(
            "Комментарий слишком длинный. Максимальная длина — 1000 символов."
        )
        return

    data = await state.get_data()

    point_id = data.get("point_id")
    report_type = data.get("report_type")

    if point_id is None or not report_type:
        await state.clear()
        await message.answer(
            "Не удалось определить пункт или причину обращения. "
            "Начните отправку жалобы заново."
        )
        return

    try:
        report_id = await save_report(
            telegram_user_id=message.from_user.id,
            point_id=point_id,
            report_type=report_type,
            comment=comment or None
        )

        await notify_admin_about_report(
            bot=message.bot,
            report_id=report_id,
            telegram_user=message.from_user,
            point_id=point_id,
            report_type=report_type,
            comment=comment or None
        )

        await state.clear()

        await message.answer(
            f"✅ Спасибо! Ваше сообщение принято.\n\n"
            f"Номер обращения: {report_id}\n"
            "Мы проверим информацию."
        )

    except Exception:
        logger.exception("Ошибка при сохранении жалобы с комментарием")

        await message.answer(
            "Не удалось сохранить обращение. "
            "Попробуйте отправить его немного позже."
        )


# -------------------------------------------------
# Пользователь пропустил комментарий
# -------------------------------------------------

@router.callback_query(
    ReportStates.waiting_comment,
    F.data.startswith("report_skip:")
)
async def skip_report_comment(
    callback: CallbackQuery,
    state: FSMContext
):
    try:
        point_id = int(callback.data.split(":")[1])

        data = await state.get_data()

        report_type = data.get("report_type")
        saved_point_id = data.get("point_id")

        if not report_type or saved_point_id != point_id:
            await state.clear()
            await callback.message.answer(
                "Не удалось определить пункт или причину обращения. "
                "Начните отправку жалобы заново."
            )
            await callback.answer()
            return

        report_id = await save_report(
            telegram_user_id=callback.from_user.id,
            point_id=point_id,
            report_type=report_type,
            comment=None
        )

        await notify_admin_about_report(
            bot=callback.bot,
            report_id=report_id,
            telegram_user=callback.from_user,
            point_id=point_id,
            report_type=report_type,
            comment=None
        )

        await state.clear()

        await callback.message.edit_text(
            f"✅ Спасибо! Ваше сообщение принято.\n\n"
            f"Номер обращения: {report_id}\n"
            "Мы проверим информацию."
        )

    except Exception:
        logger.exception("Ошибка при сохранении жалобы без комментария")

        await callback.message.answer(
            "Не удалось сохранить обращение. "
            "Попробуйте отправить его немного позже."
        )

    await callback.answer()
