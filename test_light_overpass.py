
import requests
import json

URL = "https://maps.vk.com/osm/tools/overpass/api/interpreter"

# Начнём с Коптево
OSM_ID = 445277

query = f"""
[out:json][timeout:180];
relation({OSM_ID});
out body;
>>;
out skel qt;
"""

print("=" * 60)
print("ПРОВЕРКА ОБЛЕГЧЁННОГО ЗАПРОСА")
print("=" * 60)

try:
    response = requests.post(
        URL,
        data={"data": query},
        headers={"User-Agent": "MoscowRecyclingBot/1.0"},
        timeout=(20, 200)
    )

    print("HTTP статус:", response.status_code)
    response.raise_for_status()

    data = response.json()
    elements = data.get("elements", [])

    relations = [e for e in elements if e["type"] == "relation"]
    ways = [e for e in elements if e["type"] == "way"]
    nodes = [e for e in elements if e["type"] == "node"]

    print("JSON получен успешно!")
    print("Всего объектов:", len(elements))
    print("Отношений:", len(relations))
    print("Линий:", len(ways))
    print("Узлов:", len(nodes))

    if relations:
        relation = relations[0]
        print("\nОтношение:")
        print("ID:", relation["id"])
        print("Участников:", len(relation.get("members", [])))

    if ways:
        print("\nПример линии:")
        print(json.dumps(ways[0], ensure_ascii=False)[:1000])

    if nodes:
        print("\nПример узла:")
        print(json.dumps(nodes[0], ensure_ascii=False))

except Exception as e:
    print("ОШИБКА:", repr(e))
    if "response" in locals():
        print(response.text[:1500])
