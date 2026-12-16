
import json
from pathlib import Path
from collections import Counter

from shapely.geometry import LineString
from shapely.ops import unary_union, polygonize

INPUT_FILE = Path("moscow_district_geometries.json")
OUTPUT_FILE = Path("district_geometry_validation.json")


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
        return None, "Нет внешних границ outer"

    try:
        outer_network = unary_union(outer_lines)
        outer_polygons = list(polygonize(outer_network))

        if not outer_polygons:
            return None, "Не удалось собрать внешние полигоны"

        outer = unary_union(outer_polygons)

        if inner_lines:
            inner_network = unary_union(inner_lines)
            inner_polygons = list(polygonize(inner_network))

            if inner_polygons:
                inner = unary_union(inner_polygons)
                outer = outer.difference(inner)

        if outer.is_empty:
            return None, "Получена пустая геометрия"

        return outer, None

    except Exception as e:
        return None, str(e)


def main():
    if not INPUT_FILE.exists():
        print("Не найден файл:", INPUT_FILE)
        return

    with INPUT_FILE.open("r", encoding="utf-8") as f:
        data = json.load(f)

    districts = data.get("districts", [])
    errors = data.get("errors", [])

    results = []

    stats = Counter()

    print("=" * 70)
    print("ПРОВЕРКА ГЕОМЕТРИЙ РАЙОНОВ МОСКВЫ")
    print("=" * 70)

    for district in districts:
        osm_id = district.get("osm_id")
        name = district.get("name", "Без названия")
        members = district.get("members", [])

        stats["downloaded"] += 1

        polygon, error = build_polygon(members)

        result = {
            "osm_id": osm_id,
            "name": name,
            "members_count": len(members),
            "polygon_created": polygon is not None,
            "valid": False,
            "polygon_parts": 0,
            "area": None,
            "bounds": None,
            "error": error
        }

        if polygon is not None:
            result["valid"] = polygon.is_valid
            result["polygon_parts"] = (
                len(polygon.geoms)
                if hasattr(polygon, "geoms")
                else 1
            )
            result["area"] = polygon.area
            result["bounds"] = list(polygon.bounds)

            if polygon.is_valid:
                stats["valid"] += 1
            else:
                stats["invalid"] += 1
                result["error"] = "Shapely: геометрия невалидна"

        else:
            stats["failed"] += 1

        results.append(result)

        status = "OK" if result["valid"] else "ОШИБКА"

        print(
            f"[{status}] {name} | "
            f"OSM ID: {osm_id} | "
            f"частей: {result['polygon_parts']}"
        )

        if result["error"]:
            print("  Причина:", result["error"])

    print("\n" + "=" * 70)
    print("ИТОГИ")
    print("=" * 70)

    print("Всего загружено:", stats["downloaded"])
    print("Валидных геометрий:", stats["valid"])
    print("Невалидных геометрий:", stats["invalid"])
    print("Не удалось собрать:", stats["failed"])
    print("Не загружено с сервера:", len(errors))

    print("\nРайоны с проблемами:")

    for result in results:
        if not result["valid"]:
            print(
                f"- {result['name']} "
                f"(ID {result['osm_id']}): {result['error']}"
            )

    print("\nНе загруженные районы:")

    for error in errors:
        print(
            f"- {error.get('name')} "
            f"(ID {error.get('osm_id')})"
        )

    output = {
        "source": "OpenStreetMap",
        "downloaded_count": len(districts),
        "valid_count": stats["valid"],
        "invalid_count": stats["invalid"],
        "failed_count": stats["failed"],
        "not_downloaded_count": len(errors),
        "results": results,
        "download_errors": errors
    }

    with OUTPUT_FILE.open("w", encoding="utf-8") as f:
        json.dump(output, f, ensure_ascii=False, indent=2)

    print("\nОтчёт сохранён:", OUTPUT_FILE.resolve())


if __name__ == "__main__":
    main()
