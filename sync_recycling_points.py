

from __future__ import annotations

import argparse
import csv
import json
import os
import sys
import time
from pathlib import Path
from typing import Any

import requests
from dotenv import load_dotenv


# OSM relation 102269 — административная граница Москвы, включая ТиНАО.
# Overpass area ID для relation: 3_600_000_000 + relation ID.
MOSCOW_AREA_ID = 3_600_102_269
OVERPASS_URL = "https://overpass-api.de/api/interpreter"
USER_AGENT = "RecyclingBotMoscowDataExport/1.0 (educational project)"

CSV_FILE = Path(__file__).with_name("recycling_osm_export.csv")
JSON_FILE = Path(__file__).with_name("recycling_osm_raw.json")

CSV_FIELDS = [
    "osm_type",
    "osm_id",
    "osm_url",
    "name",
    "operator",
    "latitude",
    "longitude",
    "address",
    "street",
    "house_number",
    "postcode",
    "district_osm",
    "city_district_osm",
    "suburb_osm",
    "place_osm",
    "opening_hours",
    "phone",
    "website",
    "recycling_type",
    "accepted_materials_osm",
    "category_hints",
    "address_completeness",
    "review_status",
    "tags_json",
]

# Эти соответствия — только подсказки для последующей проверки.
# Скрипт не назначает категории в базе и не утверждает, что пункт принимает материал.
CATEGORY_TAGS = {
    "recycling:plastic": "Пластик",
    "recycling:paper": "Бумага",
    "recycling:cardboard": "Бумага",
    "recycling:metal": "Металл",
    "recycling:glass": "Стекло",
    "recycling:clothes": "Одежда",
    "recycling:batteries": "Батарейки",
    "recycling:light_bulbs": "Лампочки",
    "recycling:fluorescent_tubes": "Лампочки",
}


def build_query() -> str:
    """Ищет объекты amenity=recycling в границах Москвы."""
    return f"""[out:json][timeout:180];
area({MOSCOW_AREA_ID})->.moscow;
(
  nwr[\"amenity\"=\"recycling\"](area.moscow);
);
out center tags;
"""


def make_session(proxy_url: str | None) -> requests.Session:
    session = requests.Session()
    session.headers.update({
        "User-Agent": USER_AGENT,
        "Accept": "application/json",
    })

    if proxy_url:
        # Для SOCKS используем socks5h, чтобы DNS разрешался через прокси.
        if proxy_url.startswith("socks5://"):
            proxy_url = "socks5h://" + proxy_url[len("socks5://"):]
        session.proxies.update({"http": proxy_url, "https": proxy_url})

    return session


def fetch_osm(session: requests.Session) -> dict[str, Any]:
    query = build_query()
    max_attempts = 4

    for attempt in range(1, max_attempts + 1):
        try:
            print(f"Запрос к Overpass API (попытка {attempt}/{max_attempts})...")
            response = session.post(
                OVERPASS_URL,
                data={"data": query},
                timeout=(30, 240),
            )

            if response.status_code in (429, 502, 503, 504):
                if attempt == max_attempts:
                    response.raise_for_status()
                wait_seconds = max(30, int(response.headers.get("Retry-After", "30")))
                print(
                    f"Сервер временно занят (HTTP {response.status_code}). "
                    f"Ждём {wait_seconds} секунд..."
                )
                time.sleep(wait_seconds)
                continue

            response.raise_for_status()
            payload = response.json()

            # Overpass иногда возвращает HTTP 200, но сообщает об ошибке в remark.
            if payload.get("remark"):
                raise RuntimeError(f"Overpass вернул замечание/ошибку: {payload['remark']}")

            if not isinstance(payload.get("elements"), list):
                raise RuntimeError("В ответе Overpass отсутствует список elements.")

            return payload

        except (requests.RequestException, ValueError, RuntimeError) as error:
            if attempt == max_attempts:
                raise RuntimeError(f"Не удалось получить данные из Overpass API: {error}") from error
            if isinstance(error, RuntimeError):
                raise
            wait_seconds = 15 * attempt
            print(f"Ошибка запроса: {error}. Повтор через {wait_seconds} секунд...")
            time.sleep(wait_seconds)

    raise RuntimeError("Запрос не выполнен.")


def element_coordinates(element: dict[str, Any]) -> tuple[str, str]:
    if element.get("type") == "node":
        lat, lon = element.get("lat"), element.get("lon")
    else:
        center = element.get("center") or {}
        lat, lon = center.get("lat"), center.get("lon")
    return (str(lat) if lat is not None else "", str(lon) if lon is not None else "")


def compose_address(tags: dict[str, str]) -> str:
    full = tags.get("addr:full") or tags.get("address")
    if full:
        return full

    street = tags.get("addr:street") or tags.get("addr:place") or ""
    house = tags.get("addr:housenumber", "")
    postcode = tags.get("addr:postcode", "")

    parts = []
    if street:
        parts.append(street)
    if house:
        parts.append(house)
    if postcode:
        parts.append(postcode)
    return ", ".join(parts)


def is_positive_tag(value: str) -> bool:
    return value.strip().lower() not in {"", "no", "false", "0", "none", "отсутствует"}


def category_hints(tags: dict[str, str]) -> str:
    found = []
    for key, category in CATEGORY_TAGS.items():
        value = tags.get(key, "")
        if is_positive_tag(value) and category not in found:
            found.append(category)
    return ", ".join(found)


def accepted_materials(tags: dict[str, str]) -> str:
    """Сохраняет все recycling:* теги как исходные сведения OSM."""
    values = []
    for key in sorted(tags):
        if key.startswith("recycling:"):
            values.append(f"{key}={tags[key]}")
    return "; ".join(values)


def address_completeness(tags: dict[str, str]) -> str:
    if tags.get("addr:full") or tags.get("address"):
        return "полный адрес указан строкой"
    if tags.get("addr:street") and tags.get("addr:housenumber"):
        return "есть улица и номер дома"
    if tags.get("addr:street") or tags.get("addr:place"):
        return "указана улица/место, нет номера дома"
    return "адресные теги отсутствуют"


def to_csv_row(element: dict[str, Any]) -> dict[str, str]:
    tags = element.get("tags") or {}
    lat, lon = element_coordinates(element)
    osm_type = str(element.get("type", ""))
    osm_id = str(element.get("id", ""))

    return {
        "osm_type": osm_type,
        "osm_id": osm_id,
        "osm_url": f"https://www.openstreetmap.org/{osm_type}/{osm_id}" if osm_type and osm_id else "",
        "name": tags.get("name", ""),
        "operator": tags.get("operator", ""),
        "latitude": lat,
        "longitude": lon,
        "address": compose_address(tags),
        "street": tags.get("addr:street", ""),
        "house_number": tags.get("addr:housenumber", ""),
        "postcode": tags.get("addr:postcode", ""),
        "district_osm": tags.get("addr:district", ""),
        "city_district_osm": tags.get("addr:city_district", ""),
        "suburb_osm": tags.get("addr:suburb", ""),
        "place_osm": tags.get("addr:place", ""),
        "opening_hours": tags.get("opening_hours", ""),
        "phone": tags.get("contact:phone") or tags.get("phone", ""),
        "website": tags.get("contact:website") or tags.get("website", ""),
        "recycling_type": tags.get("recycling_type", ""),
        "accepted_materials_osm": accepted_materials(tags),
        "category_hints": category_hints(tags),
        "address_completeness": address_completeness(tags),
        "review_status": "требует проверки",
        "tags_json": json.dumps(tags, ensure_ascii=False, sort_keys=True),
    }


def save_results(payload: dict[str, Any]) -> list[dict[str, str]]:
    elements = payload.get("elements", [])

    # Защита от повторов одного и того же OSM-объекта в ответе.
    unique: dict[tuple[str, str], dict[str, Any]] = {}
    for element in elements:
        key = (str(element.get("type", "")), str(element.get("id", "")))
        unique[key] = element

    rows = [to_csv_row(element) for element in unique.values()]
    rows.sort(key=lambda row: (row["district_osm"], row["address"], row["name"], row["osm_type"], row["osm_id"]))

    with JSON_FILE.open("w", encoding="utf-8") as file:
        json.dump(payload, file, ensure_ascii=False, indent=2)

    with CSV_FILE.open("w", encoding="utf-8-sig", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=CSV_FIELDS, delimiter=";")
        writer.writeheader()
        writer.writerows(rows)

    return rows


def print_summary(rows: list[dict[str, str]]) -> None:
    with_coordinates = sum(bool(r["latitude"] and r["longitude"]) for r in rows)
    with_address = sum(bool(r["address"]) for r in rows)
    with_categories = sum(bool(r["category_hints"]) for r in rows)
    districts = sorted({
        value for row in rows
        for value in (row["district_osm"], row["city_district_osm"], row["suburb_osm"])
        if value
    })

    print("\n" + "=" * 58)
    print("РЕЗУЛЬТАТ ВЫГРУЗКИ OPENSTREETMAP — МОСКВА")
    print("=" * 58)
    print(f"Найдено объектов:                 {len(rows)}")
    print(f"Есть координаты:                  {with_coordinates}")
    print(f"Есть адресные сведения:            {with_address}")
    print(f"Есть подсказки по категориям:      {with_categories}")
    print(f"Есть сведения о районах/округах:   {len(districts)} различных значений")
    print(f"CSV:  {CSV_FILE}")
    print(f"JSON: {JSON_FILE}")
    print("\nВажно: это объекты, размеченные в OpenStreetMap, а не подтверждённый реестр действующих пунктов.")
    print("Все записи имеют статус «требует проверки»; PostgreSQL не изменялась.")
    print("=" * 58)


def main() -> int:
    load_dotenv()
    parser = argparse.ArgumentParser(description="Выгрузка пунктов переработки OSM по Москве")
    parser.add_argument(
        "--no-proxy",
        action="store_true",
        help="не использовать PROXY_URL из .env",
    )
    parser.add_argument(
        "--proxy",
        default=None,
        help="задать прокси явно, например socks5://127.0.0.1:10808",
    )
    args = parser.parse_args()

    proxy_url = None if args.no_proxy else (args.proxy or os.getenv("PROXY_URL", "").strip() or None)
    if proxy_url:
        print(f"Прокси: {proxy_url}")
    else:
        print("Прокси: не используется")

    try:
        session = make_session(proxy_url)
        payload = fetch_osm(session)
        rows = save_results(payload)
        print_summary(rows)
        return 0
    except Exception as error:
        print(f"\nОШИБКА: {error}", file=sys.stderr)
        print("База данных не изменялась.", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
