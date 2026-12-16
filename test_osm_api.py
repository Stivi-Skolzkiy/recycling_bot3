
import requests
import json

OSM_ID = 442733

URL = f"https://api.openstreetmap.org/api/0.6/relation/{OSM_ID}/full.json"

print("=" * 60)
print("ПРОВЕРКА ПРЯМОГО API OPENSTREETMAP")
print("=" * 60)

try:
    response = requests.get(
        URL,
        headers={"User-Agent": "MoscowRecyclingBot/1.0"},
        timeout=(20, 120)
    )

    print("HTTP статус:", response.status_code)
    print("Размер ответа:", len(response.content), "байт")

    response.raise_for_status()

    data = response.json()
    elements = data.get("elements", [])

    relations = [e for e in elements if e["type"] == "relation"]
    ways = [e for e in elements if e["type"] == "way"]
    nodes = [e for e in elements if e["type"] == "node"]

    print("\nJSON получен успешно!")
    print("Отношений:", len(relations))
    print("Линий:", len(ways))
    print("Узлов:", len(nodes))

    if relations:
        relation = relations[0]
        print("\nНазвание:", relation.get("tags", {}).get("name"))
        print("Участников:", len(relation.get("members", [])))

    print("\nПроверка завершена.")

except Exception as e:
    print("ОШИБКА:", repr(e))
    if "response" in locals():
        print(response.text[:1000])
