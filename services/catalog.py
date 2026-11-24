
from sqlalchemy import text, bindparam

from database import AsyncSessionLocal


# Категории, которые доступны пользователю в боте
SAFE_CATEGORIES = (
    "Пластик",
    "Бумага",
    "Металл",
    "Стекло",
    "Одежда",
    "Батарейки",
    "Лампочки",
    "Крышечки",
    "Зубные щётки",
)


# Получение доступных категорий
async def get_categories():
    query = text("""
        SELECT id, name, description
        FROM categories
        WHERE name IN :category_names
        ORDER BY id
    """).bindparams(
        bindparam("category_names", expanding=True)
    )

    async with AsyncSessionLocal() as session:
        result = await session.execute(
            query,
            {"category_names": SAFE_CATEGORIES}
        )

        return result.mappings().all()


# Получение списка районов СВАО
async def get_districts():
    query = text("""
        SELECT id, name
        FROM districts
        ORDER BY name
    """)

    async with AsyncSessionLocal() as session:
        result = await session.execute(query)

        return result.mappings().all()


# Получение пунктов приёма по категории и району
async def get_points_by_category_and_district(
    category_id: int,
    district_id: int
):
    query = text("""
        SELECT DISTINCT
            p.id,
            p.name,
            p.address,
            d.name AS district_name,

            (
                SELECT STRING_AGG(
                    c2.name,
                    ', ' ORDER BY c2.name
                )
                FROM point_categories AS pc2
                JOIN categories AS c2
                    ON c2.id = pc2.category_id
                WHERE pc2.point_id = p.id
                  AND c2.name IN :category_names
            ) AS accepted_categories

        FROM points AS p

        JOIN point_categories AS pc
            ON pc.point_id = p.id

        JOIN categories AS c
            ON c.id = pc.category_id

        JOIN districts AS d
            ON d.id = p.district_id

        WHERE p.district_id = :district_id
          AND c.id = :category_id
          AND c.name IN :category_names
          AND p.is_active = TRUE

        ORDER BY p.address
    """).bindparams(
        bindparam("category_names", expanding=True)
    )

    async with AsyncSessionLocal() as session:
        result = await session.execute(
            query,
            {
                "district_id": district_id,
                "category_id": category_id,
                "category_names": SAFE_CATEGORIES,
            }
        )

        return result.mappings().all()
