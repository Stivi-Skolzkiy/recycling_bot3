
from sqlalchemy import text
from database import AsyncSessionLocal


REPORT_TYPES = {
    "closed",
    "wrong_address",
    "category_not_accepted",
    "comment",
}

REPORT_STATUSES = {
    "pending",
    "in_progress",
    "confirmed",
    "rejected",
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


async def get_point_report_details(point_id: int):
    """Получает информацию о пункте для уведомления администратора."""

    query = text("""
        SELECT
            p.id,
            p.name,
            p.address,
            d.name AS district_name
        FROM points AS p
        JOIN districts AS d ON d.id = p.district_id
        WHERE p.id = :point_id
    """)

    async with AsyncSessionLocal() as session:
        result = await session.execute(
            query,
            {"point_id": point_id}
        )
        return result.mappings().first()


async def get_reports(
    status: str | None = None,
    limit: int = 5,
    offset: int = 0
):
    """Получает список обращений с информацией о пунктах."""

    query = text("""
        SELECT
            r.id,
            r.telegram_user_id,
            r.point_id,
            r.report_type,
            r.comment,
            r.status,
            r.created_at,
            p.name AS point_name,
            p.address,
            d.name AS district_name
        FROM reports AS r
        LEFT JOIN points AS p ON p.id = r.point_id
        LEFT JOIN districts AS d ON d.id = p.district_id
        WHERE (CAST(:status AS VARCHAR) IS NULL
        OR status = CAST(:status AS VARCHAR))
        ORDER BY r.created_at DESC, r.id DESC
        LIMIT :limit
        OFFSET :offset
    """)

    async with AsyncSessionLocal() as session:
        result = await session.execute(
            query,
            {
                "status": status,
                "limit": limit,
                "offset": offset,
            }
        )
        return result.mappings().all()


async def get_report_by_id(report_id: int):
    """Получает подробную информацию об одном обращении."""

    query = text("""
        SELECT
            r.id,
            r.telegram_user_id,
            r.point_id,
            r.report_type,
            r.comment,
            r.status,
            r.created_at,
            p.name AS point_name,
            p.address,
            d.name AS district_name
        FROM reports AS r
        LEFT JOIN points AS p ON p.id = r.point_id
        LEFT JOIN districts AS d ON d.id = p.district_id
        WHERE r.id = :report_id
    """)

    async with AsyncSessionLocal() as session:
        result = await session.execute(
            query,
            {"report_id": report_id}
        )
        return result.mappings().first()


async def get_reports_count(status: str | None = None) -> int:
    """Считает количество обращений."""

    query = text("""
        SELECT COUNT(*)
        FROM reports
        WHERE (CAST(:status AS VARCHAR) IS NULL
       OR status = CAST(:status AS VARCHAR))
    """)

    async with AsyncSessionLocal() as session:
        result = await session.execute(
            query,
            {"status": status}
        )
        return result.scalar_one()


async def get_report_counts() -> dict:
    """Возвращает количество обращений по каждому статусу."""

    query = text("""
        SELECT status, COUNT(*) AS amount
        FROM reports
        GROUP BY status
    """)

    async with AsyncSessionLocal() as session:
        result = await session.execute(query)
        return {
            row["status"]: row["amount"]
            for row in result.mappings().all()
        }


async def update_report_status(
    report_id: int,
    new_status: str
) -> bool:
    """Изменяет статус обращения."""

    if new_status not in REPORT_STATUSES:
        raise ValueError("Неизвестный статус обращения.")

    query = text("""
        UPDATE reports
        SET status = :status
        WHERE id = :report_id
        RETURNING id
    """)

    async with AsyncSessionLocal() as session:
        result = await session.execute(
            query,
            {
                "status": new_status,
                "report_id": report_id,
            }
        )

        updated_id = result.scalar_one_or_none()
        await session.commit()

        return updated_id is not None
async def test_reports():
    print("Все обращения:", await get_reports_count())
    print("Новые:", await get_reports_count("pending"))
    print("На рассмотрении:", await get_reports_count("in_progress"))
    print("Подтверждённые:", await get_reports_count("confirmed"))
    print("Отклонённые:", await get_reports_count("rejected"))

    print("Счётчики:", await get_report_counts())

    reports = await get_reports(limit=5)
    print("Последние обращения:", reports)