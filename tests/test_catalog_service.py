
import pytest

from services import catalog


class FakeMappings:
    """Имитирует результат SQL-запроса в формате mappings."""

    def __init__(self, rows):
        self.rows = rows

    def all(self):
        return self.rows


class FakeResult:
    """Имитирует результат выполнения SQL-запроса."""

    def __init__(self, rows):
        self.rows = rows

    def mappings(self):
        return FakeMappings(self.rows)


class FakeSession:
    """Имитирует асинхронную сессию PostgreSQL."""

    def __init__(self, rows):
        self.rows = rows
        self.executed_query = None
        self.executed_params = None

    async def __aenter__(self):
        return self

    async def __aexit__(self, exc_type, exc_value, traceback):
        return False

    async def execute(self, query, params=None):
        self.executed_query = query
        self.executed_params = params
        return FakeResult(self.rows)


@pytest.mark.asyncio
async def test_get_categories(monkeypatch):
    """Проверяем получение категорий."""

    expected = [
        {"id": 1, "name": "Пластик", "description": "Пластиковые отходы"},
        {"id": 2, "name": "Бумага", "description": "Макулатура"},
    ]

    session = FakeSession(expected)

    monkeypatch.setattr(
        catalog,
        "AsyncSessionLocal",
        lambda: session
    )

    result = await catalog.get_categories()

    assert result == expected
    assert session.executed_params["category_names"] == catalog.SAFE_CATEGORIES


@pytest.mark.asyncio
async def test_get_districts(monkeypatch):
    """Проверяем получение списка районов."""

    expected = [
        {"id": 1, "name": "Алексеевский"},
        {"id": 2, "name": "Бибирево"},
    ]

    session = FakeSession(expected)

    monkeypatch.setattr(
        catalog,
        "AsyncSessionLocal",
        lambda: session
    )

    result = await catalog.get_districts()

    assert result == expected
    assert "SELECT id, name" in str(session.executed_query)


@pytest.mark.asyncio
async def test_get_points_by_category_and_district(monkeypatch):
    """Проверяем поиск пунктов по категории и району."""

    expected = [
        {
            "id": 10,
            "name": "Пункт приёма",
            "address": "улица Примерная, дом 1",
            "district_name": "Алексеевский",
            "accepted_categories": "Пластик, Стекло",
        }
    ]

    session = FakeSession(expected)

    monkeypatch.setattr(
        catalog,
        "AsyncSessionLocal",
        lambda: session
    )

    result = await catalog.get_points_by_category_and_district(
        category_id=1,
        district_id=5
    )

    assert result == expected
    assert session.executed_params["category_id"] == 1
    assert session.executed_params["district_id"] == 5
    assert session.executed_params["category_names"] == catalog.SAFE_CATEGORIES
