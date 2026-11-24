
from sqlalchemy import text, bindparam
from database import AsyncSessionLocal
from services.catalog import SAFE_CATEGORIES


async def add_favorite(
    telegram_user_id: int,
    point_id: int
) -> bool:
    query = text("""
        INSERT INTO favorites (telegram_user_id, point_id)
        VALUES (:user_id, :point_id)
        ON CONFLICT (telegram_user_id, point_id) DO NOTHING
        RETURNING id
    """)

    async with AsyncSessionLocal() as session:
        result = await session.execute(
            query,
            {
                "user_id": telegram_user_id,
                "point_id": point_id
            }
        )

        favorite_id = result.scalar_one_or_none()
        await session.commit()

        return favorite_id is not None


async def get_favorites(telegram_user_id: int):
    query = text("""
        SELECT
            p.id,
            p.name,
            p.address,
            d.name AS district_name,
            f.created_at,

            (
                SELECT STRING_AGG(
                    c.name,
                    ', ' ORDER BY c.name
                )
                FROM point_categories AS pc
                JOIN categories AS c
                    ON c.id = pc.category_id
                WHERE pc.point_id = p.id
                  AND c.name IN :category_names
            ) AS accepted_categories

        FROM favorites AS f

        JOIN points AS p
            ON p.id = f.point_id

        JOIN districts AS d
            ON d.id = p.district_id

        WHERE f.telegram_user_id = :user_id
          AND p.is_active = TRUE

        ORDER BY f.created_at DESC
    """).bindparams(
        bindparam("category_names", expanding=True)
    )

    async with AsyncSessionLocal() as session:
        result = await session.execute(
            query,
            {
                "user_id": telegram_user_id,
                "category_names": SAFE_CATEGORIES
            }
        )

        return result.mappings().all()


async def remove_favorite(
    telegram_user_id: int,
    point_id: int
) -> bool:
    query = text("""
        DELETE FROM favorites
        WHERE telegram_user_id = :user_id
          AND point_id = :point_id
        RETURNING id
    """)

    async with AsyncSessionLocal() as session:
        result = await session.execute(
            query,
            {
                "user_id": telegram_user_id,
                "point_id": point_id
            }
        )

        favorite_id = result.scalar_one_or_none()
        await session.commit()

        return favorite_id is not None
