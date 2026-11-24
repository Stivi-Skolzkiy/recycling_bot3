
from handlers.start import router as start_router
from handlers.catalog import router as catalog_router
from handlers.favorites import router as favorites_router
from handlers.reports import router as reports_router


def test_all_routers_are_imported():
    """Проверяем, что все основные обработчики доступны."""

    routers = [
        start_router,
        catalog_router,
        favorites_router,
        reports_router,
    ]

    assert len(routers) == 4
    assert all(router is not None for router in routers)


def test_reports_router_has_handlers():
    """Проверяем, что обработчик жалоб содержит маршруты."""

    assert len(reports_router.message.handlers) > 0
    assert len(reports_router.callback_query.handlers) > 0


def test_catalog_router_has_handlers():
    """Проверяем наличие обработчиков каталога."""

    assert len(catalog_router.message.handlers) > 0
    assert len(catalog_router.callback_query.handlers) > 0


def test_favorites_router_has_handlers():
    """Проверяем наличие обработчиков избранного."""

    assert len(favorites_router.callback_query.handlers) > 0
