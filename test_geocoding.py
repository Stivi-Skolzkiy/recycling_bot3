
import requests

url = "https://nominatim.openstreetmap.org/search"

params = {
    "q": "Красная площадь, Москва",
    "format": "json",
    "limit": 1
}

headers = {
    "User-Agent": "RecyclingBot/1.0 (educational project)"
}

proxies = {
    "http": "socks5h://127.0.0.1:10808",
    "https": "socks5h://127.0.0.1:10808"
}

try:
    response = requests.get(
        url,
        params=params,
        headers=headers,
        proxies=proxies,
        timeout=20
    )

    response.raise_for_status()

    results = response.json()

    if results:
        print("Подключение успешно!")
        print("Название:", results[0]["display_name"])
        print("Широта:", results[0]["lat"])
        print("Долгота:", results[0]["lon"])
    else:
        print("Подключение есть, но адрес не найден.")

except requests.RequestException as error:
    print("Ошибка подключения:")
    print(error)
