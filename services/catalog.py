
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


# Получение списка административных округов
async def get_administrative_districts():
    query = text("""
        SELECT id, name, short_name
        FROM administrative_districts
        ORDER BY id
    """)

    async with AsyncSessionLocal() as session:
        result = await session.execute(query)

        return result.mappings().all()


# Получение районов.
# Если передан administrative_district_id,
# возвращаются только районы выбранного округа.
async def get_districts(administrative_district_id: int | None = None):
    if administrative_district_id is None:
        query = text("""
            SELECT id, name
            FROM districts
            ORDER BY name
        """)

        params = {}

    else:
        query = text("""
            SELECT id, name
            FROM districts
            WHERE administrative_district_id = :administrative_district_id
            ORDER BY name
        """)

        params = {
            "administrative_district_id": administrative_district_id
        }

    async with AsyncSessionLocal() as session:
        result = await session.execute(query, params)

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



# Поиск пунктов приёма поблизости от координат пользователя
async def get_nearby_points_by_category(
    category_id: int,
    latitude: float,
    longitude: float,
    radius_km: float = 5.0,
    limit: int = 20
):
    query = text("""
        WITH candidates AS (
            SELECT DISTINCT
                p.id,
                p.name,
                p.address,
                p.latitude,
                p.longitude,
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

            WHERE c.id = :category_id
              AND c.name IN :category_names
              AND p.is_active = TRUE
              AND p.latitude IS NOT NULL
              AND p.longitude IS NOT NULL
        ),

        distances AS (
            SELECT
                *,
                6371 * 2 * ASIN(
                    SQRT(
                        LEAST(
                            1.0,
                            GREATEST(
                                0.0,
                                POWER(
                                    SIN(
                                        RADIANS(latitude - :latitude) / 2
                                    ),
                                    2
                                )
                                +
                                COS(RADIANS(:latitude))
                                * COS(RADIANS(latitude))
                                * POWER(
                                    SIN(
                                        RADIANS(longitude - :longitude) / 2
                                    ),
                                    2
                                )
                            )
                        )
                    )
                ) AS distance_km

            FROM candidates
        )

        SELECT *
        FROM distances
        WHERE distance_km <= :radius_km
        ORDER BY distance_km ASC
        LIMIT :limit
    """).bindparams(
        bindparam("category_names", expanding=True)
    )

    async with AsyncSessionLocal() as session:
        result = await session.execute(
            query,
            {
                "category_id": category_id,
                "latitude": latitude,
                "longitude": longitude,
                "radius_km": radius_km,
                "limit": limit,
                "category_names": SAFE_CATEGORIES,
            }
        )

        return result.mappings().all()
