
import asyncio
import time
import requests

from sqlalchemy import text
from database import AsyncSessionLocal


# Настройки OpenStreetMap
GEOCODING_URL = "https://nominatim.openstreetmap.org/search"

HEADERS = {
    "User-Agent": "RecyclingBot/1.0 (recycling locations educational project)"
}

PROXIES = {
    "http": "socks5h://127.0.0.1:10808",
    "https": "socks5h://127.0.0.1:10808"
}


async def get_test_points():
    """Получаем первые 5 пунктов из базы данных."""

    query = text("""
        SELECT
            p.id,
            p.name,
            p.address,
            d.name AS district_name
        FROM points AS p
        JOIN districts AS d
            ON d.id = p.district_id
        WHERE p.is_active = TRUE
        ORDER BY p.id
        LIMIT 5
    """)

    async with AsyncSessionLocal() as session:
        result = await session.execute(query)
        return result.mappings().all()


def geocode_address(address):
    """Ищем координаты адреса через OpenStreetMap."""

    params = {
        "q": f"{address}, Москва, Россия",
        "format": "jsonv2",
        "limit": 1,
        "countrycodes": "ru"
    }

    response = requests.get(
        GEOCODING_URL,
        params=params,
        headers=HEADERS,
        proxies=PROXIES,
        timeout=30
    )

    response.raise_for_status()

    results = response.json()

    if not results:
        return None

    return results[0]


async def main():

    print("=" * 55)
    print("ТЕСТ ГЕОКОДИРОВАНИЯ ПУНКТОВ ИЗ БАЗЫ")
    print("=" * 55)

    points = await get_test_points()

    if not points:
        print("В базе не найдено активных пунктов.")
        return

    print(f"\nПолучено пунктов для проверки: {len(points)}\n")

    found = 0
    not_found = 0

    for index, point in enumerate(points, start=1):

        print("-" * 55)
        print(f"Пункт {index} из {len(points)}")
        print(f"ID: {point['id']}")
        print(f"Название: {point['name']}")
        print(f"Адрес: {point['address']}")
        print(f"Район: {point['district_name']}")

        try:
            result = geocode_address(point["address"])

            if result:
                found += 1

                print("\nРЕЗУЛЬТАТ:")
                print("Найденное место:", result["display_name"])
                print("Широта:", result["lat"])
                print("Долгота:", result["lon"])

            else:
                not_found += 1
                print("\nАдрес не найден.")

        except requests.RequestException as error:
            not_found += 1
            print("\nОшибка запроса:", error)

        # Соблюдаем ограничение Nominatim:
        # не более одного запроса в секунду.
        if index < len(points):
            time.sleep(1.1)

    print("\n" + "=" * 55)
    print("ИТОГИ ПРОВЕРКИ")
    print("=" * 55)
    print("Всего проверено:", len(points))
    print("Найдено:", found)
    print("Не найдено или ошибка:", not_found)
    print("\nБаза данных не изменялась.")


if __name__ == "__main__":
    asyncio.run(main())
