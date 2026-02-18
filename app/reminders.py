from __future__ import annotations

from datetime import datetime, timezone

from aiogram import Bot

from app.db import Database
from app.i18n import LANG_EN, LANG_RU
from app.weather_api import OpenWeatherClient, WeatherApiError


def utc_today() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%d")


def utc_hour() -> int:
    return datetime.now(timezone.utc).hour


def pick_name(lang: str, name: str) -> str:
    names = {
        "morning": {"uz": "Ertalab", "ru": "Утро", "en": "Morning"},
        "midday": {"uz": "Kunduzi", "ru": "День", "en": "Midday"},
        "evening": {"uz": "Kechqurun", "ru": "Вечер", "en": "Evening"},
    }
    return names[name].get(lang, names[name]["uz"])


async def send_due(bot: Bot, db: Database, weather: OpenWeatherClient, reminder_name: str) -> None:
    today = utc_today()
    users = await db.due_users(reminder_name, today)
    for user in users:
        lang = user.get("language", "uz")
        try:
            data = await weather.one_call(float(user["lat"]), float(user["lon"]))
            current = data["current"]
            desc = current.get("weather", [{}])[0].get("description", "-")
            temp = float(current.get("temp", 0))
            pop = int(float((data.get("hourly") or [{}])[0].get("pop", 0)) * 100)
            if lang == LANG_RU:
                text = (
                    f"🔔 {pick_name(lang, reminder_name)}\n"
                    f"📍 {user['city_name']}\n"
                    f"🌡 {temp:.1f}°C | ☁️ {desc}\n"
                    f"🌧 Вероятность дождя: {pop}%"
                )
            elif lang == LANG_EN:
                text = (
                    f"🔔 {pick_name(lang, reminder_name)}\n"
                    f"📍 {user['city_name']}\n"
                    f"🌡 {temp:.1f}°C | ☁️ {desc}\n"
                    f"🌧 Rain chance: {pop}%"
                )
            else:
                text = (
                    f"🔔 {pick_name(lang, reminder_name)}\n"
                    f"📍 {user['city_name']}\n"
                    f"🌡 {temp:.1f}°C | ☁️ {desc}\n"
                    f"🌧 Yomg'ir ehtimoli: {pop}%"
                )
            await bot.send_message(user["user_id"], text)
            await db.mark_reminder_sent(int(user["user_id"]), reminder_name, today)
        except WeatherApiError:
            continue
        except Exception:
            continue


async def reminder_tick(bot: Bot, db: Database, weather: OpenWeatherClient) -> None:
    hour = utc_hour()
    # UTC default slots to keep implementation simple and predictable.
    if hour == 5:
        await send_due(bot, db, weather, "morning")
    elif hour == 11:
        await send_due(bot, db, weather, "midday")
    elif hour == 17:
        await send_due(bot, db, weather, "evening")
