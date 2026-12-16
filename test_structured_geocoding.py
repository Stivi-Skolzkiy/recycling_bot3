
import requests
import time

URL = "https://nominatim.openstreetmap.org/search"

HEADERS = {
    "User-Agent": "RecyclingBot/1.0 (educational project)"
}

PROXIES = {
    "http": "socks5h://127.0.0.1:10808",
    "https": "socks5h://127.0.0.1:10808"
}

ADDRESSES = [
    {
        "original": "Звёздный бульвар, 23, стр. 1",
        "street": "23 Звёздный бульвар"
    },
    {
        "original": "проспект Мира, 119, стр. 23",
        "street": "119 проспект Мира"
    },
    {
        "original": "проспект Мира, 91, корп. 1",
        "street": "91 проспект Мира"
    }
]


def search_address(street):

    params = {
        "street": street,
        "city": "Москва",
        "country": "Россия",
        "format": "jsonv2",
        "addressdetails": 1,
        "limit": 3
    }

    response = requests.get(
        URL,
        params=params,
        headers=HEADERS,
        proxies=PROXIES,
        timeout=30
    )

    response.raise_for_status()
    return response.json()


def main():

    for item in ADDRESSES:

        print("\n" + "=" * 60)
        print("Исходный адрес:", item["original"])
        print("Структурированный запрос:", item["street"])

        try:
            results = search_address(item["street"])

            if not results:
                print("Совпадений нет.")

            for result in results:
                print("\nНайденный объект:")
                print(result["display_name"])
                print("Широта:", result["lat"])
                print("Долгота:", result["lon"])
                print("Адресные данные:", result.get("address", {}))

        except requests.RequestException as error:
            print("Ошибка запроса:", error)

        time.sleep(1.1)


if __name__ == "__main__":
    main()
