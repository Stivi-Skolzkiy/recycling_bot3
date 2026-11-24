
import pytest

from services.reports import add_report, REPORT_TYPES


def test_report_types_not_empty():
    """Проверяем, что существуют допустимые типы жалоб."""
    assert len(REPORT_TYPES) > 0


def test_report_types_are_correct():
    """Проверяем допустимые типы жалоб."""
    expected_types = {
        "closed",
        "wrong_address",
        "category_not_accepted",
        "comment",
    }

    assert REPORT_TYPES == expected_types


@pytest.mark.asyncio
async def test_invalid_report_type():
    """Проверяем, что неизвестный тип жалобы отклоняется."""

    with pytest.raises(ValueError):
        await add_report(
            telegram_user_id=123456789,
            point_id=1,
            report_type="unknown_type",
        )
