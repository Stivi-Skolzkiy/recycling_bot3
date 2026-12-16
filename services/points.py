
from sqlalchemy import text, bindparam

from database import AsyncSessionLocal


# ============================================================
# ПОЛУЧЕНИЕ СПИСКА ПУНКТОВ
# ============================================================


async def get_points(
    active_only: bool | None = None,
    search: str | None = None,
    district_id: int | None = None,
    limit: int = 5,
    offset: int = 0
):
    conditions = []
    params = {
        "limit": limit,
        "offset": offset
    }

    if active_only is not None:
        conditions.append("p.is_active = :active_only")
        params["active_only"] = active_only

    if search:
        conditions.append(
            "(p.name ILIKE :search OR p.address ILIKE :search)"
        )
        params["search"] = f"%{search}%"

    if district_id is not None:
        conditions.append("p.district_id = :district_id")
        params["district_id"] = district_id

    where_clause = ""

    if conditions:
        where_clause = "WHERE " + " AND ".join(conditions)

    query = text(f"""
        SELECT
            p.id,
            COALESCE(NULLIF(p.name, ''), p.address) AS display_name,
            p.name,
            p.address,
            p.working_hours,
            p.description,
            p.is_active,
            d.name AS district_name

        FROM points AS p

        JOIN districts AS d
            ON d.id = p.district_id

        {where_clause}

        ORDER BY p.id DESC

        LIMIT :limit
        OFFSET :offset
    """)

    async with AsyncSessionLocal() as session:
        result = await session.execute(query, params)
        return result.mappings().all()


# ============================================================
# ПОДСЧЁТ КОЛИЧЕСТВА ПУНКТОВ
# ============================================================



# Получение количества пунктов с учётом фильтров
async def get_points_count(
    active_only=None,
    search=None,
    district_id=None
):
    conditions = []
    params = {}

    if active_only is not None:
        conditions.append("p.is_active = :active_only")
        params["active_only"] = active_only

    if search:
        conditions.append(
            "(p.name ILIKE :search OR p.address ILIKE :search)"
        )
        params["search"] = f"%{search}%"

    if district_id is not None:
        conditions.append("p.district_id = :district_id")
        params["district_id"] = district_id

    where_clause = ""

    if conditions:
        where_clause = "WHERE " + " AND ".join(conditions)

    query = text(f"""
        SELECT COUNT(*)
        FROM points AS p
        {where_clause}
    """)

    async with AsyncSessionLocal() as session:
        result = await session.execute(query, params)
        return result.scalar_one()


# ============================================================
# ПОЛУЧЕНИЕ ИНФОРМАЦИИ О ПУНКТЕ
# ============================================================

async def get_point_by_id(point_id: int):
    query = text("""
        SELECT
            p.id,

            COALESCE(
                NULLIF(p.name, ''),
                p.address
            ) AS display_name,

            p.name,
            p.address,
            p.district_id,

            d.name AS district_name,
            d.administrative_district_id,

            ad.name AS administrative_district_name,
            ad.short_name AS administrative_district_short_name,

            p.working_hours,
            p.description,
            p.is_active,
            p.verification_status,

            STRING_AGG(
                c.name,
                ', ' ORDER BY c.name
            ) AS categories

        FROM points AS p

        JOIN districts AS d
            ON d.id = p.district_id

        LEFT JOIN administrative_districts AS ad
            ON ad.id = d.administrative_district_id

        LEFT JOIN point_categories AS pc
            ON pc.point_id = p.id

        LEFT JOIN categories AS c
            ON c.id = pc.category_id

        WHERE p.id = :point_id

        GROUP BY
            p.id,
            d.id,
            d.name,
            d.administrative_district_id,
            ad.id,
            ad.name,
            ad.short_name
    """)

    async with AsyncSessionLocal() as session:
        result = await session.execute(
            query,
            {"point_id": point_id}
        )

        return result.mappings().first()


# ============================================================
# ПОЛУЧЕНИЕ ID КАТЕГОРИЙ ПУНКТА
# ============================================================

async def get_point_category_ids(point_id: int):
    query = text("""
        SELECT category_id
        FROM point_categories
        WHERE point_id = :point_id
        ORDER BY category_id
    """)

    async with AsyncSessionLocal() as session:
        result = await session.execute(
            query,
            {"point_id": point_id}
        )

        return [
            row["category_id"]
            for row in result.mappings().all()
        ]


# ============================================================
# ПОЛУЧЕНИЕ АДМИНИСТРАТИВНЫХ ОКРУГОВ
# ============================================================

async def get_admin_districts():
    query = text("""
        SELECT
            id,
            name,
            short_name

        FROM administrative_districts

        ORDER BY id
    """)

    async with AsyncSessionLocal() as session:
        result = await session.execute(query)
        return result.mappings().all()


# ============================================================
# ПОЛУЧЕНИЕ РАЙОНОВ АДМИНИСТРАТИВНОГО ОКРУГА
# ============================================================

async def get_districts_by_admin(admin_district_id: int):
    query = text("""
        SELECT
            id,
            name,
            administrative_district_id

        FROM districts

        WHERE administrative_district_id = :admin_district_id

        ORDER BY name
    """)

    async with AsyncSessionLocal() as session:
        result = await session.execute(
            query,
            {"admin_district_id": admin_district_id}
        )

        return result.mappings().all()


# ============================================================
# ПОЛУЧЕНИЕ КАТЕГОРИЙ
# ============================================================

async def get_all_categories():
    query = text("""
        SELECT
            id,
            name,
            description

        FROM categories

        ORDER BY id
    """)

    async with AsyncSessionLocal() as session:
        result = await session.execute(query)
        return result.mappings().all()


# ============================================================
# ДОБАВЛЕНИЕ НОВОГО ПУНКТА
# ============================================================

async def add_point(
    name: str,
    address: str,
    district_id: int,
    category_ids: list[int],
    working_hours: str | None = None,
    description: str | None = None
):
    async with AsyncSessionLocal() as session:
        try:
            # Проверяем существование района
            district_query = text("""
                SELECT id
                FROM districts
                WHERE id = :district_id
            """)

            district_result = await session.execute(
                district_query,
                {"district_id": district_id}
            )

            if district_result.scalar_one_or_none() is None:
                raise ValueError("Выбранный район не найден.")

            # Проверяем категории
            if not category_ids:
                raise ValueError(
                    "Необходимо выбрать хотя бы одну категорию."
                )

            category_query = text("""
                SELECT id
                FROM categories
                WHERE id IN :category_ids
            """).bindparams(
                bindparam("category_ids", expanding=True)
            )

            category_result = await session.execute(
                category_query,
                {"category_ids": category_ids}
            )

            existing_category_ids = {
                row["id"]
                for row in category_result.mappings().all()
            }

            if existing_category_ids != set(category_ids):
                raise ValueError(
                    "Одна или несколько категорий не найдены."
                )

            # Добавляем пункт
            insert_point_query = text("""
                INSERT INTO points (
                    name,
                    address,
                    district_id,
                    working_hours,
                    description,
                    source,
                    verification_status,
                    is_active
                )

                VALUES (
                    :name,
                    :address,
                    :district_id,
                    :working_hours,
                    :description,
                    'Добавлено администратором',
                    'unverified',
                    TRUE
                )

                RETURNING id
            """)

            point_result = await session.execute(
                insert_point_query,
                {
                    "name": name or None,
                    "address": address,
                    "district_id": district_id,
                    "working_hours": working_hours,
                    "description": description
                }
            )

            point_id = point_result.scalar_one()

            # Добавляем связи с категориями
            insert_categories_query = text("""
                INSERT INTO point_categories (
                    point_id,
                    category_id
                )

                VALUES (
                    :point_id,
                    :category_id
                )
            """)

            for category_id in category_ids:
                await session.execute(
                    insert_categories_query,
                    {
                        "point_id": point_id,
                        "category_id": category_id
                    }
                )

            await session.commit()

            return point_id

        except Exception:
            await session.rollback()
            raise


# ============================================================
# ИЗМЕНЕНИЕ ОСНОВНЫХ ДАННЫХ ПУНКТА
# ============================================================


async def update_point_field(
    point_id: int,
    field: str,
    value
):
    allowed_fields = {
        "name",
        "address",
        "district_id",
        "working_hours",
        "description"
    }

    if field not in allowed_fields:
        raise ValueError("Недопустимое поле для изменения.")

    query = text(f"""
        UPDATE points
        SET {field} = :value
        WHERE id = :point_id
        RETURNING id, district_id
    """)

    async with AsyncSessionLocal() as session:
        result = await session.execute(
            query,
            {
                "point_id": point_id,
                "value": value
            }
        )

        updated_point = result.mappings().one_or_none()

        await session.commit()

        if updated_point is None:
            return None

        print(
            f"[ADMIN] Точка {updated_point['id']}: "
            f"district_id = {updated_point['district_id']}"
        )

        return updated_point["id"]


# ============================================================
# ЗАМЕНА КАТЕГОРИЙ ПУНКТА
# ============================================================

async def update_point_categories(
    point_id: int,
    category_ids: list[int]
):
    if not category_ids:
        raise ValueError(
            "Необходимо выбрать хотя бы одну категорию."
        )

    async with AsyncSessionLocal() as session:
        try:
            # Проверяем существование пункта
            point_query = text("""
                SELECT id
                FROM points
                WHERE id = :point_id
            """)

            point_result = await session.execute(
                point_query,
                {"point_id": point_id}
            )

            if point_result.scalar_one_or_none() is None:
                raise ValueError("Пункт не найден.")

            # Проверяем категории
            category_query = text("""
                SELECT id
                FROM categories
                WHERE id IN :category_ids
            """).bindparams(
                bindparam("category_ids", expanding=True)
            )

            category_result = await session.execute(
                category_query,
                {"category_ids": category_ids}
            )

            existing_category_ids = {
                row["id"]
                for row in category_result.mappings().all()
            }

            if existing_category_ids != set(category_ids):
                raise ValueError(
                    "Одна или несколько категорий не найдены."
                )

            # Удаляем старые связи
            delete_query = text("""
                DELETE FROM point_categories
                WHERE point_id = :point_id
            """)

            await session.execute(
                delete_query,
                {"point_id": point_id}
            )

            # Создаём новые связи
            insert_query = text("""
                INSERT INTO point_categories (
                    point_id,
                    category_id
                )

                VALUES (
                    :point_id,
                    :category_id
                )
            """)

            for category_id in category_ids:
                await session.execute(
                    insert_query,
                    {
                        "point_id": point_id,
                        "category_id": category_id
                    }
                )

            await session.commit()

            return True

        except Exception:
            await session.rollback()
            raise


# ============================================================
# АКТИВАЦИЯ / ДЕАКТИВАЦИЯ ПУНКТА
# ============================================================

async def set_point_active(
    point_id: int,
    is_active: bool
):
    query = text("""
        UPDATE points

        SET is_active = :is_active

        WHERE id = :point_id

        RETURNING id
    """)

    async with AsyncSessionLocal() as session:
        result = await session.execute(
            query,
            {
                "point_id": point_id,
                "is_active": is_active
            }
        )

        updated = result.scalar_one_or_none()

        await session.commit()

        return updated
