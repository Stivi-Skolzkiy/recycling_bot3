
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton


# ==========================================
# ГЛАВНОЕ МЕНЮ АДМИНИСТРАТОРА
# ==========================================

def get_admin_menu_keyboard():
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="📋 Все обращения",
                    callback_data="admin:list:all:0"
                )
            ],
            [
                InlineKeyboardButton(
                    text="🆕 Новые обращения",
                    callback_data="admin:list:pending:0"
                )
            ],
            [
                InlineKeyboardButton(
                    text="🔄 На рассмотрении",
                    callback_data="admin:list:in_progress:0"
                )
            ],
            [
                InlineKeyboardButton(
                    text="✅ Подтверждённые",
                    callback_data="admin:list:confirmed:0"
                )
            ],
            [
                InlineKeyboardButton(
                    text="❌ Не подтверждённые",
                    callback_data="admin:list:rejected:0"
                )
            ],
            [
                InlineKeyboardButton(
                    text="♻️ Управление пунктами",
                    callback_data="admin:points:menu"
                )
            ],
        ]
    )


# ==========================================
# СПИСОК ОБРАЩЕНИЙ
# ==========================================

def get_admin_reports_keyboard(
    reports,
    status: str,
    page: int,
    total_pages: int
):
    buttons = []

    status_icons = {
        "pending": "🆕",
        "in_progress": "🔄",
        "confirmed": "✅",
        "rejected": "❌",
    }

    for report in reports:
        report_id = report["id"]
        icon = status_icons.get(report["status"], "⚠️")

        buttons.append([
            InlineKeyboardButton(
                text=f"{icon} Обращение №{report_id}",
                callback_data=f"admin:report:{report_id}:{status}:{page}"
            )
        ])

    navigation = []

    if page > 0:
        navigation.append(
            InlineKeyboardButton(
                text="⬅️",
                callback_data=f"admin:list:{status}:{page - 1}"
            )
        )

    if page + 1 < total_pages:
        navigation.append(
            InlineKeyboardButton(
                text="➡️",
                callback_data=f"admin:list:{status}:{page + 1}"
            )
        )

    if navigation:
        buttons.append(navigation)

    buttons.append([
        InlineKeyboardButton(
            text="🏠 В меню администратора",
            callback_data="admin:menu"
        )
    ])

    return InlineKeyboardMarkup(inline_keyboard=buttons)


# ==========================================
# КАРТОЧКА ОБРАЩЕНИЯ
# ==========================================

def get_admin_report_keyboard(
    report_id: int,
    status: str,
    page: int,
    filter_status: str
):
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="🔄 На рассмотрении",
                    callback_data=(
                        f"admin:set:{report_id}:in_progress:"
                        f"{filter_status}:{page}"
                    )
                )
            ],
            [
                InlineKeyboardButton(
                    text="✅ Подтвердить",
                    callback_data=(
                        f"admin:set:{report_id}:confirmed:"
                        f"{filter_status}:{page}"
                    )
                )
            ],
            [
                InlineKeyboardButton(
                    text="❌ Не подтвердить",
                    callback_data=(
                        f"admin:set:{report_id}:rejected:"
                        f"{filter_status}:{page}"
                    )
                )
            ],
            [
                InlineKeyboardButton(
                    text="⬅️ Назад к обращениям",
                    callback_data=f"admin:list:{filter_status}:{page}"
                )
            ],
            [
                InlineKeyboardButton(
                    text="🏠 В меню администратора",
                    callback_data="admin:menu"
                )
            ],
        ]
    )


# ==========================================
# МЕНЮ УПРАВЛЕНИЯ ПУНКТАМИ
# ==========================================

def get_admin_points_menu_keyboard():
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="➕ Добавить новый пункт",
                    callback_data="admin:points:add"
                )
            ],
            [
                InlineKeyboardButton(
                    text="📋 Все пункты",
                    callback_data="admin:points:list:all:0"
                )
            ],
            [
                InlineKeyboardButton(
                    text="🟢 Активные пункты",
                    callback_data="admin:points:list:active:0"
                )
            ],
            [
                InlineKeyboardButton(
                    text="⚪ Неактивные пункты",
                    callback_data="admin:points:list:inactive:0"
                )
            ],
            [
                InlineKeyboardButton(
                    text="🔎 Найти пункт",
                    callback_data="admin:points:search"
                )
            ],
            [
                InlineKeyboardButton(
                    text="🏠 В меню администратора",
                    callback_data="admin:menu"
                )
            ],
            [
    InlineKeyboardButton(
        text="🏙 По административному округу",
        callback_data="admin:points:area"
                )
            ],
        ]
    )


# ==========================================
# СПИСОК ПУНКТОВ С ПАГИНАЦИЕЙ
# ==========================================

def get_admin_points_keyboard(
    points,
    status: str,
    page: int,
    total_pages: int
):
    buttons = []

    for point in points:
        point_id = point["id"]
        display_name = point["display_name"]

        icon = "🟢" if point["is_active"] else "⚪"

        buttons.append([
            InlineKeyboardButton(
                text=f"{icon} №{point_id} — {display_name[:35]}",
                callback_data=(
                    f"admin:points:item:{point_id}:{status}:{page}"
                )
            )
        ])

    navigation = []

    if page > 0:
        navigation.append(
            InlineKeyboardButton(
                text="⬅️",
                callback_data=(
                    f"admin:points:list:{status}:{page - 1}"
                )
            )
        )

    if page + 1 < total_pages:
        navigation.append(
            InlineKeyboardButton(
                text="➡️",
                callback_data=(
                    f"admin:points:list:{status}:{page + 1}"
                )
            )
        )

    if navigation:
        buttons.append(navigation)

    buttons.append([
        InlineKeyboardButton(
            text="⬅️ К управлению пунктами",
            callback_data="admin:points:menu"
        )
    ])

    buttons.append([
        InlineKeyboardButton(
            text="🏠 В меню администратора",
            callback_data="admin:menu"
        )
    ])

    return InlineKeyboardMarkup(inline_keyboard=buttons)


# ==========================================
# КАРТОЧКА ПУНКТА
# ==========================================

def get_admin_point_keyboard(
    point_id: int,
    is_active: bool,
    filter_status: str,
    page: int
):
    if is_active:
        action_button = InlineKeyboardButton(
            text="⚪ Деактивировать пункт",
            callback_data=(
                f"admin:points:toggle:{point_id}:0:"
                f"{filter_status}:{page}"
            )
        )
    else:
        action_button = InlineKeyboardButton(
            text="🟢 Активировать пункт",
            callback_data=(
                f"admin:points:toggle:{point_id}:1:"
                f"{filter_status}:{page}"
            )
        )

    return InlineKeyboardMarkup(
        inline_keyboard=[
            [action_button],
            [
                InlineKeyboardButton(
                    text="✏️ Редактировать пункт",
                    callback_data=f"admin:points:edit:{point_id}"
                )
            ],
            [
                InlineKeyboardButton(
                    text="⬅️ Назад к списку",
                    callback_data=(
                        f"admin:points:list:{filter_status}:{page}"
                    )
                )
            ],
            [
                InlineKeyboardButton(
                    text="🏠 В меню администратора",
                    callback_data="admin:menu"
                )
            ],
        ]
    )


# ==========================================
# ВЫБОР АДМИНИСТРАТИВНОГО ОКРУГА
# ==========================================

def get_admin_districts_keyboard(
    admin_districts,
    callback_prefix: str = "admin:points:add:admin"
):
    buttons = []

    for district in admin_districts:
        buttons.append([
            InlineKeyboardButton(
                text=f"{district['short_name']} — {district['name']}",
                callback_data=f"{callback_prefix}:{district['id']}"
            )
        ])

    buttons.append([
        InlineKeyboardButton(
            text="❌ Отмена",
            callback_data="admin:points:add:cancel"
        )
    ])

    return InlineKeyboardMarkup(inline_keyboard=buttons)


# ==========================================
# ВЫБОР РАЙОНА
# ==========================================

def get_admin_districts_list_keyboard(
    districts,
    callback_prefix: str = "admin:points:add:district",
    back_callback: str = "admin:points:add:back:admin",
    cancel_callback: str = "admin:points:add:cancel"
):
    buttons = []

    for district in districts:
        buttons.append([
            InlineKeyboardButton(
                text=district["name"],
                callback_data=f"{callback_prefix}:{district['id']}"
            )
        ])

    buttons.append([
        InlineKeyboardButton(
            text="⬅️ К выбору округа",
            callback_data=back_callback
        )
    ])

    buttons.append([
        InlineKeyboardButton(
            text="❌ Отмена",
            callback_data=cancel_callback
        )
    ])

    return InlineKeyboardMarkup(inline_keyboard=buttons)
# ==========================================
# ВЫБОР КАТЕГОРИЙ
# ==========================================

def get_admin_categories_keyboard(
    categories,
    selected_ids: list[int],
    callback_prefix: str = "admin:points:add:category"
):
    buttons = []

    for category in categories:
        category_id = category["id"]

        if category_id in selected_ids:
            icon = "✅"
        else:
            icon = "▫️"

        buttons.append([
            InlineKeyboardButton(
                text=f"{icon} {category['name']}",
                callback_data=f"{callback_prefix}:{category_id}"
            )
        ])

    buttons.append([
        InlineKeyboardButton(
            text="➡️ Продолжить",
            callback_data="admin:points:add:categories:done"
        )
    ])

    buttons.append([
        InlineKeyboardButton(
            text="❌ Отмена",
            callback_data="admin:points:add:cancel"
        )
    ])

    return InlineKeyboardMarkup(inline_keyboard=buttons)


# ==========================================
# ПРОПУСК НЕОБЯЗАТЕЛЬНОГО ПОЛЯ
# ==========================================

def get_admin_skip_keyboard():
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="⏭ Пропустить",
                    callback_data="admin:points:add:skip"
                )
            ],
            [
                InlineKeyboardButton(
                    text="❌ Отмена",
                    callback_data="admin:points:add:cancel"
                )
            ]
        ]
    )


# ==========================================
# ПОДТВЕРЖДЕНИЕ ДОБАВЛЕНИЯ
# ==========================================

def get_admin_point_confirm_keyboard():
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="✅ Сохранить пункт",
                    callback_data="admin:points:add:confirm"
                )
            ],
            [
                InlineKeyboardButton(
                    text="❌ Отменить добавление",
                    callback_data="admin:points:add:cancel"
                )
            ]
        ]
    )


# ==========================================
# МЕНЮ РЕДАКТИРОВАНИЯ ПУНКТА
# ==========================================

def get_admin_point_edit_keyboard(point_id: int):
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="📝 Изменить название",
                    callback_data=f"admin:points:edit:field:{point_id}:name"
                )
            ],
            [
                InlineKeyboardButton(
                    text="📍 Изменить адрес",
                    callback_data=f"admin:points:edit:field:{point_id}:address"
                )
            ],
            [
                InlineKeyboardButton(
                    text="🏙 Изменить административный округ",
                    callback_data=f"admin:points:edit:admin:{point_id}"
                )
            ],
            [
                InlineKeyboardButton(
                    text="♻️ Изменить категории",
                    callback_data=f"admin:points:edit:categories:{point_id}"
                )
            ],
            [
                InlineKeyboardButton(
                    text="🕒 Изменить график работы",
                    callback_data=f"admin:points:edit:field:{point_id}:working_hours"
                )
            ],
            [
                InlineKeyboardButton(
                    text="📄 Изменить описание",
                    callback_data=f"admin:points:edit:field:{point_id}:description"
                )
            ],
            [
                InlineKeyboardButton(
                    text="⬅️ Назад к пункту",
                    callback_data=f"admin:points:edit:back:{point_id}"
                )
            ]
        ]
    )
# ==========================================
# КНОПКА ОТМЕНЫ РЕДАКТИРОВАНИЯ
# ==========================================

def get_admin_edit_cancel_keyboard(point_id: int):
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="❌ Отмена",
                    callback_data=f"admin:points:edit:back:{point_id}"
                )
            ]
        ]
    )


# ==========================================
# ФИЛЬТРАЦИЯ ПУНКТОВ ПО ОКРУГУ И РАЙОНУ
# ==========================================

def get_admin_points_area_keyboard(admin_districts):
    buttons = []

    for district in admin_districts:
        buttons.append([
            InlineKeyboardButton(
                text=f"{district['short_name']} — {district['name']}",
                callback_data=f"admin:points:area:admin:{district['id']}"
            )
        ])

    buttons.append([
        InlineKeyboardButton(
            text="⬅️ К управлению пунктами",
            callback_data="admin:points:menu"
        )
    ])

    return InlineKeyboardMarkup(inline_keyboard=buttons)


def get_admin_points_district_keyboard(districts):
    buttons = []

    for district in districts:
        buttons.append([
            InlineKeyboardButton(
                text=district["name"],
                callback_data=f"admin:points:area:district:{district['id']}"
            )
        ])

    buttons.append([
        InlineKeyboardButton(
            text="⬅️ К выбору округа",
            callback_data="admin:points:area"
        )
    ])

    buttons.append([
        InlineKeyboardButton(
            text="🏠 В меню администратора",
            callback_data="admin:menu"
        )
    ])

    return InlineKeyboardMarkup(inline_keyboard=buttons)
