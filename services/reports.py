
from sqlalchemy import text
from database import AsyncSessionLocal


REPORT_TYPES = {
    "closed",
    "wrong_address",
    "category_not_accepted",
    "comment",
}


async def add_report(
    telegram_user_id: int,
    point_id: int,
    report_type: str,
    comment: str | None = None
):
    if report_type not in REPORT_TYPES:
        raise ValueError("Неизвестный тип жалобы.")

    query = text("""
        INSERT INTO reports (
            telegram_user_id,
            point_id,
            report_type,
            comment
        )
        VALUES (
            :user_id,
            :point_id,
            :report_type,
            :comment
        )
        RETURNING id
    """)

    async with AsyncSessionLocal() as session:
        result = await session.execute(
            query,
            {
                "user_id": telegram_user_id,
                "point_id": point_id,
                "report_type": report_type,
                "comment": comment,
            }
        )

        report_id = result.scalar_one()

        await session.commit()

        return report_id


async def point_exists(point_id: int) -> bool:
    query = text("""
        SELECT EXISTS(
            SELECT 1
            FROM points
            WHERE id = :point_id
              AND is_active = TRUE
        )
    """)

    async with AsyncSessionLocal() as session:
        result = await session.execute(
            query,
            {"point_id": point_id}
        )

        return result.scalar_one()