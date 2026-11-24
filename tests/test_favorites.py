
import pytest

from services import favorites

class FakeResult:
    """Имитирует результат запроса к базе данных."""

    def __init__(self, value):
        self.value = value

    def scalar_one_or_none(self):
        return self.value

class FakeSession:
    """Имитирует асинхронную сессию PostgreSQL."""

    def __init__(self, result_value):
        self.result_value = result_value
        self.committed = False
        self.executed_query = None
        self.executed_params = None

    async def __aenter__(self):
        return self

    async def __aexit__(self, exc_type, exc_value, traceback):
        return False

    async def execute(self, query, params):
        self.executed_query = query
        self.executed_params = params
        return FakeResult(self.result_value)

    async def commit(self):
        self.committed = True

@pytest.mark.asyncio
async def test_add_favorite_success(monkeypatch):
    """Проверяем успешное добавление в избранное."""

    session = FakeSession(result_value=10)

    monkeypatch.setattr(
        favorites,
        "AsyncSessionLocal",
        lambda: session
    )

    result = await favorites.add_favorite(
        telegram_user_id=123456789,
        point_id=5
    )

    assert result is True
    assert session.committed is True
    assert session.executed_params == {
        "user_id": 123456789,
        "point_id": 5
    }

@pytest.mark.asyncio
async def test_add_existing_favorite(monkeypatch):
    """Проверяем повторное добавление уже существующего пункта."""

    session = FakeSession(result_value=None)

    monkeypatch.setattr(
        favorites,
        "AsyncSessionLocal",
        lambda: session
    )

    result = await favorites.add_favorite(
        telegram_user_id=123456789,
        point_id=5
    )

    assert result is False
    assert session.committed is True

@pytest.mark.asyncio
async def test_remove_favorite_success(monkeypatch):
    """Проверяем успешное удаление из избранного."""

    session = FakeSession(result_value=10)

    monkeypatch.setattr(
        favorites,
        "AsyncSessionLocal",
        lambda: session
    )

    result = await favorites.remove_favorite(
        telegram_user_id=123456789,
        point_id=5
    )

    assert result is True
    assert session.committed is True

@pytest.mark.asyncio
async def test_remove_missing_favorite(monkeypatch):
    """Проверяем удаление пункта, которого нет в избранном."""

    session = FakeSession(result_value=None)

    monkeypatch.setattr(
        favorites,
        "AsyncSessionLocal",
        lambda: session
    )

    result = await favorites.remove_favorite(
        telegram_user_id=123456789,
        point_id=5
    )

    assert result is False
    assert session.committed is True