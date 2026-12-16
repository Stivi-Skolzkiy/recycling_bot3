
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

TEST_ADDRESSES = [
    {
        "address": "Звёздный бульвар, 23, стр. 1",
        "district": "Алексеевский район"
    },
    {
        "address": "проспект Мира, 119, стр. 23",
        "district": "Алексеевский район"
    },
    {
        "address": "проспект Мира, 91, корп. 1",
        "district": "Алексеевский район"
    }
]


def search_address(query):

    params = {
        "q": query,
        "format": "jsonv2",
        "limit": 3,
        "countrycodes": "ru"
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

    for item in TEST_ADDRESSES:

        address = item["address"]
        district = item["district"]

        queries = [
            f"{address}, Москва, Россия",
            f"{address}, {district}, Москва, Россия"
        ]

        print("\n" + "=" * 65)
        print("ИСХОДНЫЙ АДРЕС:", address)
        print("РАЙОН:", district)

        for query in queries:

            print("\nЗапрос:", query)

            try:
                results = search_address(query)

                if not results:
                    print("Совпадений нет.")

                for result in results:
                    print("\nНайдено:")
                    print(result["display_name"])
                    print("Широта:", result["lat"])
                    print("Долгота:", result["lon"])

            except requests.RequestException as error:
                print("Ошибка:", error)

            time.sleep(1.1)


if __name__ == "__main__":
    main()
