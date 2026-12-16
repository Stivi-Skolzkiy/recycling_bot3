
import csv
import json
import re
from pathlib import Path
from collections import Counter, defaultdict

from shapely.geometry import LineString, Point
from shapely.ops import unary_union, polygonize


# ============================================================
# ФАЙЛЫ
# ============================================================

OSM_FILE = Path("recycling_osm_export.csv")
GEOMETRIES_FILE = Path("moscow_district_geometries.json")
DATABASE_DISTRICTS_FILE = Path("database_districts_export.csv")

OUTPUT_FILE = Path("recycling_osm_with_districts.csv")
UNMATCHED_FILE = Path("recycling_osm_unmatched.csv")


# ============================================================
# НОРМАЛИЗАЦИЯ НАЗВАНИЙ
# ============================================================

def normalize_name(value):
    value = (value or "").strip().lower()
    value = value.replace("ё", "е")
    value = re.sub(r"\s+", " ", value)
    value = re.sub(r"^район\s+", "", value)
    value = re.sub(r"\s+район$", "", value)
    return value.strip()


# OSM-названия районов, которые объединены
# в одну запись в нашей базе данных.

ALIASES = {
    "бирюлево восточное": "бирюлево",
    "бирюлево западное": "бирюлево",

    "восточное дегунино": "дегунино",
    "западное дегунино": "дегунино",

    "восточное измайлово": "измайлово",
    "северное измайлово": "измайлово",

    "орехово-борисово северное": "орехово-борисово",
    "орехово-борисово южное": "орехово-борисово",

    "северное бутово": "бутово",
    "южное бутово": "бутово",

    "северное медведково": "медведково",
    "южное медведково": "медведково",

    "северное тушино": "тушино",
    "южное тушино": "тушино",

    "чертаново северное": "чертаново",
    "чертаново центральное": "чертаново",
    "чертаново южное": "чертаново",
}


def map_osm_name_to_database(osm_name, database_names):
    normalized = normalize_name(osm_name)

    # Сначала проверяем точное совпадение.
    if normalized in database_names:
        return normalized

    # Затем проверяем объединённые районы.
    mapped = ALIASES.get(normalized)

    if mapped and mapped in database_names:
        return mapped

    return None


# ============================================================
# ПОСТРОЕНИЕ ГЕОМЕТРИИ РАЙОНА
# ============================================================

def build_lines(members, role):
    lines = []

    for member in members:
        if member.get("type") != "way":
            continue

        if member.get("role") != role:
            continue

        coordinates = member.get("geometry", [])

        points = [
            (point["lon"], point["lat"])
            for point in coordinates
            if "lon" in point and "lat" in point
        ]

        if len(points) < 2:
            continue

        try:
            line = LineString(points)

            if line.is_valid and not line.is_empty:
                lines.append(line)

        except Exception:
            continue

    return lines


def build_polygon(members):
    outer_lines = build_lines(members, "outer")
    inner_lines = build_lines(members, "inner")

    if not outer_lines:
        return None

    try:
        outer_network = unary_union(outer_lines)
        outer_polygons = list(polygonize(outer_network))

        if not outer_polygons:
            return None

        outer = unary_union(outer_polygons)

        if inner_lines:
            inner_network = unary_union(inner_lines)
            inner_polygons = list(polygonize(inner_network))

            if inner_polygons:
                inner = unary_union(inner_polygons)
                outer = outer.difference(inner)

        if outer.is_empty or not outer.is_valid:
            return None

        return outer

    except Exception:
        return None


# ============================================================
# ЗАГРУЗКА РАЙОНОВ ИЗ БАЗЫ ДАННЫХ
# ============================================================

def load_database_districts():
    districts = []

    with DATABASE_DISTRICTS_FILE.open(
        "r", encoding="utf-8-sig", newline=""
    ) as file:
        reader = csv.DictReader(file, delimiter=";")

        for row in reader:
            name = row["district_name"].strip()

            districts.append({
                "id": row["district_id"],
                "name": name,
                "normalized": normalize_name(name),
                "administrative_district_id":
                    row["administrative_district_id"],
                "administrative_district_name":
                    row["administrative_district_name"],
                "administrative_district_short_name":
                    row["administrative_district_short_name"],
            })

    return districts


# ============================================================
# ЗАГРУЗКА ГЕОМЕТРИЙ
# ============================================================

def load_geometries(database_districts):
    with GEOMETRIES_FILE.open("r", encoding="utf-8") as file:
        data = json.load(file)

    districts_data = data["districts"]

    database_by_name = {
        district["normalized"]: district
        for district in database_districts
    }

    geometries = []
    errors = []

    for item in districts_data:
        osm_name = item.get("name", "").strip()
        osm_id = str(item.get("osm_id", ""))

        database_name = map_osm_name_to_database(
            osm_name,
            database_by_name
        )

        if database_name is None:
            errors.append(
                f"Не найден район в БД: {osm_name} (OSM ID {osm_id})"
            )
            continue

        database_district = database_by_name[database_name]

        polygon = build_polygon(item.get("members", []))

        if polygon is None:
            errors.append(
                f"Не удалось построить геометрию: {osm_name}"
            )
            continue

        geometries.append({
            "osm_id": osm_id,
            "osm_name": osm_name,
            "polygon": polygon,
            "database_district_id": database_district["id"],
            "database_district_name": database_district["name"],
            "administrative_district_id":
                database_district["administrative_district_id"],
            "administrative_district_name":
                database_district["administrative_district_name"],
            "administrative_district_short_name":
                database_district["administrative_district_short_name"],
        })

    return geometries, errors


# ============================================================
# ОПРЕДЕЛЕНИЕ РАЙОНА ПО КООРДИНАТАМ
# ============================================================

def find_district(latitude, longitude, geometries):
    try:
        point = Point(float(longitude), float(latitude))
    except (TypeError, ValueError):
        return None, "некорректные координаты"

    if not (-90 <= float(latitude) <= 90):
        return None, "некорректная широта"

    if not (-180 <= float(longitude) <= 180):
        return None, "некорректная долгота"

    # Сначала ищем точку внутри полигона.
    matches = [
        district
        for district in geometries
        if district["polygon"].contains(point)
    ]

    if len(matches) == 1:
        return matches[0], "определён"

    if len(matches) > 1:
        return None, "несколько совпадений"

    # Если точка находится точно на границе,
    # contains() её не обнаружит. Проверяем covers().
    boundary_matches = [
        district
        for district in geometries
        if district["polygon"].covers(point)
    ]

    if len(boundary_matches) == 1:
        return boundary_matches[0], "на границе"

    if len(boundary_matches) > 1:
        return None, "на границе нескольких районов"

    return None, "не найден район"


# ============================================================
# ОСНОВНАЯ ОБРАБОТКА
# ============================================================

def main():
    print("=" * 65)
    print("РАСПРЕДЕЛЕНИЕ OSM-ТОЧЕК ПО РАЙОНАМ МОСКВЫ")
    print("=" * 65)

    for path in [
        OSM_FILE,
        GEOMETRIES_FILE,
        DATABASE_DISTRICTS_FILE,
    ]:
        if not path.exists():
            print(f"\nОШИБКА: файл не найден: {path}")
            return

    database_districts = load_database_districts()

    print(f"\nРайонов в базе данных: {len(database_districts)}")

    geometries, geometry_errors = load_geometries(
        database_districts
    )

    print(f"Загружено геометрий: {len(geometries)}")

    if geometry_errors:
        print("\nОшибки сопоставления геометрий:")

        for error in geometry_errors:
            print(" -", error)

    with OSM_FILE.open(
        "r", encoding="utf-8-sig", newline=""
    ) as file:
        reader = csv.DictReader(file, delimiter=";")
        osm_points = list(reader)

    print(f"Всего объектов OSM: {len(osm_points)}")

    results = []
    unmatched = []

    district_counts = Counter()
    administrative_counts = Counter()
    status_counts = Counter()

    for index, row in enumerate(osm_points, start=1):
        district, status = find_district(
            row.get("latitude"),
            row.get("longitude"),
            geometries,
        )

        result = dict(row)

        result["database_district_id"] = ""
        result["database_district_name"] = ""
        result["administrative_district_id"] = ""
        result["administrative_district_name"] = ""
        result["administrative_district_short_name"] = ""
        result["osm_district_name"] = ""
        result["osm_district_id"] = ""
        result["district_assignment_status"] = status

        status_counts[status] += 1

        if district is not None:
            result["database_district_id"] = (
                district["database_district_id"]
            )
            result["database_district_name"] = (
                district["database_district_name"]
            )
            result["administrative_district_id"] = (
                district["administrative_district_id"]
            )
            result["administrative_district_name"] = (
                district["administrative_district_name"]
            )
            result["administrative_district_short_name"] = (
                district["administrative_district_short_name"]
            )
            result["osm_district_name"] = district["osm_name"]
            result["osm_district_id"] = district["osm_id"]

            district_counts[
                district["database_district_name"]
            ] += 1

            administrative_counts[
                district["administrative_district_name"]
            ] += 1

        else:
            unmatched.append(result)

        results.append(result)

        if index % 100 == 0:
            print(f"Обработано: {index}/{len(osm_points)}")

    # ========================================================
    # СОХРАНЕНИЕ РЕЗУЛЬТАТОВ
    # ========================================================

    if not results:
        print("\nНет объектов для сохранения.")
        return

    fieldnames = list(results[0].keys())

    with OUTPUT_FILE.open(
        "w", encoding="utf-8-sig", newline=""
    ) as file:
        writer = csv.DictWriter(
            file,
            fieldnames=fieldnames,
            delimiter=";",
            extrasaction="ignore",
        )
        writer.writeheader()
        writer.writerows(results)

    with UNMATCHED_FILE.open(
        "w", encoding="utf-8-sig", newline=""
    ) as file:
        writer = csv.DictWriter(
            file,
            fieldnames=fieldnames,
            delimiter=";",
            extrasaction="ignore",
        )
        writer.writeheader()
        writer.writerows(unmatched)

    # ========================================================
    # ОТЧЁТ
    # ========================================================

    assigned = len(results) - len(unmatched)

    print("\n" + "=" * 65)
    print("ИТОГИ ОБРАБОТКИ")
    print("=" * 65)

    print(f"Всего объектов: {len(results)}")
    print(f"Район определён: {assigned}")
    print(f"Не удалось определить: {len(unmatched)}")

    print("\nСтатусы:")

    for status, count in status_counts.most_common():
        print(f"  {status}: {count}")

    print("\nРАСПРЕДЕЛЕНИЕ ПО АДМИНИСТРАТИВНЫМ ОКРУГАМ")

    for name, count in sorted(administrative_counts.items()):
        print(f"  {name}: {count}")

    print("\nРАСПРЕДЕЛЕНИЕ ПО РАЙОНАМ БАЗЫ ДАННЫХ")

    for name, count in sorted(district_counts.items()):
        print(f"  {name}: {count}")

    print("\n" + "=" * 65)
    print("ФАЙЛЫ СОХРАНЕНЫ")
    print("=" * 65)

    print(f"Основной файл: {OUTPUT_FILE.resolve()}")
    print(f"Нераспределённые точки: {UNMATCHED_FILE.resolve()}")

    if geometry_errors:
        print(
            "\nВНИМАНИЕ: есть ошибки сопоставления геометрий. "
            "Перед импортом нужно их разобрать."
        )


if __name__ == "__main__":
    main()
