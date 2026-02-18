import os
from dataclasses import dataclass

from dotenv import load_dotenv


load_dotenv()


@dataclass(frozen=True)
class Settings:
    telegram_bot_token: str
    openweather_api_key: str
    database_path: str = "weather_bot.db"


def get_settings() -> Settings:
    token = os.getenv("TELEGRAM_BOT_TOKEN", "").strip()
    api_key = os.getenv("OPENWEATHER_API_KEY", "").strip()
    db_path = os.getenv("DATABASE_PATH", "weather_bot.db").strip()
    if not token:
        raise RuntimeError("TELEGRAM_BOT_TOKEN is not configured")
    if not api_key:
        raise RuntimeError("OPENWEATHER_API_KEY is not configured")
    return Settings(
        telegram_bot_token=token,
        openweather_api_key=api_key,
        database_path=db_path,
    )
