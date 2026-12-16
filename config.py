
import os
from dataclasses import dataclass

from dotenv import load_dotenv

# Загружаем настройки из файла .env
load_dotenv()


@dataclass
class Settings:
    # Telegram
    bot_token: str
    admin_chat_id: int | None

    # PostgreSQL
    db_host: str
    db_port: int
    db_name: str
    db_user: str
    db_password: str

    # Прокси
    proxy_url: str


def load_settings() -> Settings:
    """Считывает настройки проекта из файла .env."""

    admin_chat_id = os.getenv("ADMIN_CHAT_ID", "").strip()

    return Settings(
        # Telegram
        bot_token=os.getenv("BOT_TOKEN", ""),
        admin_chat_id=int(admin_chat_id) if admin_chat_id else None,

        # PostgreSQL
        db_host=os.getenv("DB_HOST", "localhost"),
        db_port=int(os.getenv("DB_PORT", "5432")),
        db_name=os.getenv("DB_NAME", ""),
        db_user=os.getenv("DB_USER", "postgres"),
        db_password=os.getenv("DB_PASSWORD", ""),

        # Прокси
        proxy_url=os.getenv(
            "PROXY_URL",
            "socks5://127.0.0.1:10808"
        ),
    )


settings = load_settings()


# Проверяем настройки
if not settings.db_name:
    raise ValueError("Не указано название базы данных в файле .env")

if not settings.db_password:
    raise ValueError("Не указан пароль PostgreSQL в файле .env")
