
from services.catalog import SAFE_CATEGORIES


def test_safe_categories_not_empty():
    """Проверяем, что список доступных категорий не пустой."""
    assert len(SAFE_CATEGORIES) > 0


def test_safe_categories_are_unique():
    """Проверяем, что в списке нет повторяющихся категорий."""
    assert len(SAFE_CATEGORIES) == len(set(SAFE_CATEGORIES))


def test_safe_categories_contains_required_values():
    """Проверяем наличие всех категорий, доступных пользователю."""
    required_categories = {
        "Пластик",
        "Бумага",
        "Металл",
        "Стекло",
        "Одежда",
        "Батарейки",
        "Лампочки",
        "Крышечки",
        "Зубные щётки",
    }

    assert set(SAFE_CATEGORIES) == required_categories
