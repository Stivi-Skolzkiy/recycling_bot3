
import requests
import json

URL = "https://maps.vk.com/osm/tools/overpass/api/interpreter"
OSM_ID = 364001  # Мещанский район

query = f"""
[out:json][timeout:180];
relation({OSM_ID});
out geom;
"""

print("=" * 60)
print("ПРОВЕРКА OVERPASS: МЕЩАНСКИЙ РАЙОН")
print("=" * 60)

try:
    response = requests.post(
        URL,
        data={"data": query},
        headers={"User-Agent": "MoscowRecyclingBot/1.0"},
        timeout=(20, 200)
    )

    print("HTTP статус:", response.status_code)
    print("Content-Type:", response.headers.get("Content-Type"))
    print("Размер ответа:", len(response.content), "байт")

    response.raise_for_status()

    data = response.json()

    elements = data.get("elements", [])
    print("JSON получен успешно!")
    print("Количество объектов:", len(elements))

    for element in elements:
        print(
            "Тип:", element.get("type"),
            "| ID:", element.get("id"),
            "| Участников:", len(element.get("members", []))
        )

    if any(
        element.get("type") == "relation"
        and element.get("id") == OSM_ID
        for element in elements
    ):
        print("\nМЕЩАНСКИЙ РАЙОН УСПЕШНО ПОЛУЧЕН!")
    else:
        print("\nВНИМАНИЕ: нужная relation не найдена.")

except requests.exceptions.RequestException as e:
    print("Ошибка HTTP/сети:", e)

except json.JSONDecodeError:
    print("Сервер вернул не JSON.")
    print(response.text[:1500])

except Exception as e:
    print("Неожиданная ошибка:", repr(e))
