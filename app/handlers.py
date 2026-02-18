from __future__ import annotations

import asyncio
import os
from datetime import datetime, timezone
from typing import Any

from aiogram import F, Router
from aiogram.enums import ParseMode
from aiogram.filters import Command, CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import Message

from app.db import Database
from app.formatters import fmt_time, localize_condition, localize_weekday, smart_tip
from app.i18n import LANG_EN, LANG_RU, LANG_UZ, SUPPORTED_LANGS, aqi_label, t
from app.keyboards import (
    LANG_LABELS,
    forecast_keyboard,
    language_keyboard,
    location_keyboard,
    main_keyboard,
    reminders_keyboard,
    settings_keyboard,
)
from app.weather_api import OpenWeatherClient, WeatherApiError


class FlowState(StatesGroup):
    choosing_language = State()
    waiting_city = State()


def create_router(db: Database, weather: OpenWeatherClient) -> Router:
    router = Router()
    welcome_sticker_id = os.getenv("WELCOME_STICKER_FILE_ID", "").strip()
    admin_ids_raw = os.getenv("ADMIN_USER_IDS", "").strip()
    admin_usernames_raw = os.getenv("ADMIN_USERNAMES", "").strip()
    admin_ids: set[int] = set()
    if admin_ids_raw:
        normalized_raw = admin_ids_raw.replace(";", ",").replace("\n", ",")
        for chunk in normalized_raw.split(","):
            item = chunk.strip().strip("'\"")
            if item.isdigit():
                admin_ids.add(int(item))
    admin_usernames: set[str] = set()
    if admin_usernames_raw:
        normalized_raw = admin_usernames_raw.replace(";", ",").replace("\n", ",")
        for chunk in normalized_raw.split(","):
            item = chunk.strip().lstrip("@").lower()
            if item:
                admin_usernames.add(item)

    def detect_lang(text: str | None) -> str | None:
        if not text:
            return None
        normalized = text.strip()
        for code, label in LANG_LABELS.items():
            if normalized == label:
                return code
        return None

    async def get_user_lang(user_id: int) -> str:
        await db.ensure_user(user_id)
        await db.touch_user(user_id)
        user = await db.get_user(user_id)
        if not user:
            return LANG_UZ
        lang = user.get("language") or LANG_UZ
        return lang if lang in SUPPORTED_LANGS else LANG_UZ

    async def render_current(user: dict[str, Any], lang: str) -> str:
        data = await weather.one_call(user["lat"], user["lon"])
        current = data["current"]
        weather_desc = current.get("weather", [{}])[0].get("description", "-")
        rain_prob = 0.0
        if data.get("hourly"):
            rain_prob = float(data["hourly"][0].get("pop", 0.0))
        tip = smart_tip(lang, rain_prob, float(current.get("temp", 0)))

        lines = []
        city = user.get("city_name") or "Unknown"
        lines.append(f"📍 <b>{city}</b>")
        if lang == LANG_RU:
            lines.extend(
                [
                    f"🌡 Температура: <b>{current.get('temp', 0):.1f}°C</b>",
                    f"🤗 Ощущается: {current.get('feels_like', 0):.1f}°C",
                    f"☁️ Погода: {localize_condition(weather_desc, lang)}",
                    f"💧 Влажность: {current.get('humidity', 0)}%",
                    f"💨 Ветер: {current.get('wind_speed', 0)} м/с",
                    f"🧭 Давление: {current.get('pressure', 0)} hPa",
                    f"👁 Видимость: {int(current.get('visibility', 0) / 1000)} км",
                    f"🌅 Рассвет: {fmt_time(current.get('sunrise', 0), data.get('timezone_offset', 0))}",
                    f"🌇 Закат: {fmt_time(current.get('sunset', 0), data.get('timezone_offset', 0))}",
                ]
            )
        elif lang == LANG_EN:
            lines.extend(
                [
                    f"🌡 Temperature: <b>{current.get('temp', 0):.1f}°C</b>",
                    f"🤗 Feels like: {current.get('feels_like', 0):.1f}°C",
                    f"☁️ Condition: {localize_condition(weather_desc, lang)}",
                    f"💧 Humidity: {current.get('humidity', 0)}%",
                    f"💨 Wind: {current.get('wind_speed', 0)} m/s",
                    f"🧭 Pressure: {current.get('pressure', 0)} hPa",
                    f"👁 Visibility: {int(current.get('visibility', 0) / 1000)} km",
                    f"🌅 Sunrise: {fmt_time(current.get('sunrise', 0), data.get('timezone_offset', 0))}",
                    f"🌇 Sunset: {fmt_time(current.get('sunset', 0), data.get('timezone_offset', 0))}",
                ]
            )
        else:
            lines.extend(
                [
                    f"🌡 Harorat: <b>{current.get('temp', 0):.1f}°C</b>",
                    f"🤗 His qilinadi: {current.get('feels_like', 0):.1f}°C",
                    f"☁️ Holat: {localize_condition(weather_desc, lang)}",
                    f"💧 Namlik: {current.get('humidity', 0)}%",
                    f"💨 Shamol: {current.get('wind_speed', 0)} m/s",
                    f"🧭 Bosim: {current.get('pressure', 0)} hPa",
                    f"👁 Ko'rinish: {int(current.get('visibility', 0) / 1000)} km",
                    f"🌅 Quyosh chiqishi: {fmt_time(current.get('sunrise', 0), data.get('timezone_offset', 0))}",
                    f"🌇 Quyosh botishi: {fmt_time(current.get('sunset', 0), data.get('timezone_offset', 0))}",
                ]
            )
        if data.get("alerts"):
            if lang == LANG_RU:
                lines.append("⚠️ Есть погодные предупреждения.")
            elif lang == LANG_EN:
                lines.append("⚠️ Weather alerts are active.")
            else:
                lines.append("⚠️ Ob-havo ogohlantirishlari mavjud.")
        lines.append("")
        lines.append(tip)
        return "\n".join(lines)

    async def render_hourly(user: dict[str, Any], lang: str) -> str:
        data = await weather.one_call(user["lat"], user["lon"])
        city = user.get("city_name") or "Unknown"
        hourly = data.get("hourly", [])[:8]
        if lang == LANG_RU:
            title = f"🕒 Почасовой прогноз: <b>{city}</b>"
        elif lang == LANG_EN:
            title = f"🕒 Hourly forecast: <b>{city}</b>"
        else:
            title = f"🕒 Soatlik prognoz: <b>{city}</b>"
        lines = [title]
        tz_off = data.get("timezone_offset", 0)
        for h in hourly:
            tm = fmt_time(h.get("dt", 0), tz_off)
            temp = h.get("temp", 0)
            pop = int(float(h.get("pop", 0.0)) * 100)
            desc = localize_condition(h.get("weather", [{}])[0].get("description", "-"), lang)
            lines.append(f"{tm} | {temp:.1f}°C | {pop}% 🌧 | {desc}")
        return "\n".join(lines)

    async def render_daily(user: dict[str, Any], lang: str) -> str:
        data = await weather.one_call(user["lat"], user["lon"])
        city = user.get("city_name") or "Unknown"
        daily = data.get("daily", [])[:7]
        if lang == LANG_RU:
            title = f"📅 Прогноз на 7 дней: <b>{city}</b>"
        elif lang == LANG_EN:
            title = f"📅 7-day forecast: <b>{city}</b>"
        else:
            title = f"📅 7 kunlik prognoz: <b>{city}</b>"
        lines = [title]
        tz_off = data.get("timezone_offset", 0)
        for d in daily:
            dt = datetime.fromtimestamp(int(d.get("dt", 0)) + tz_off, tz=timezone.utc)
            day = localize_weekday(dt, lang)
            tmin = d.get("temp", {}).get("min", 0)
            tmax = d.get("temp", {}).get("max", 0)
            pop = int(float(d.get("pop", 0.0)) * 100)
            desc = localize_condition(d.get("weather", [{}])[0].get("description", "-"), lang)
            lines.append(f"{day} | {tmin:.0f}/{tmax:.0f}°C | {pop}% 🌧 | {desc}")
        return "\n".join(lines)

    async def render_aqi(user: dict[str, Any], lang: str) -> str:
        city = user.get("city_name") or "Unknown"
        aqi_data = await weather.air_quality(user["lat"], user["lon"])
        aqi = int(aqi_data.get("main", {}).get("aqi", 0))
        label = aqi_label(aqi, lang)
        if lang == LANG_RU:
            return f"🌫 AQI: <b>{city}</b>\nУровень: <b>{aqi}</b> ({label})"
        if lang == LANG_EN:
            return f"🌫 AQI: <b>{city}</b>\nLevel: <b>{aqi}</b> ({label})"
        return f"🌫 AQI: <b>{city}</b>\nDaraja: <b>{aqi}</b> ({label})"

    async def with_loading(message: Message, lang: str) -> Message:
        return await message.answer(t(lang, "loading"))

    async def ensure_location_or_prompt(message: Message, lang: str, user: dict[str, Any]) -> bool:
        if user.get("lat") is not None and user.get("lon") is not None:
            return True
        await message.answer(t(lang, "ask_location"), reply_markup=location_keyboard(lang))
        return False

    def welcome_card(lang: str, name: str) -> str:
        if lang == LANG_RU:
            return (
                f"✨ <b>Добро пожаловать, {name}!</b>\n"
                "🌤 <b>@havomalumotbot</b> — ваш ежедневный погодный помощник\n\n"
                "• Текущая погода\n"
                "• Почасовой и 7-дневный прогноз\n"
                "• AQI и предупреждения о дожде\n"
                "• Умные советы по одежде и активности\n\n"
                "Нажмите кнопку ниже и начнем 🚀"
            )
        if lang == LANG_EN:
            return (
                f"✨ <b>Welcome, {name}!</b>\n"
                "🌤 <b>@havomalumotbot</b> is your daily weather assistant\n\n"
                "• Current weather\n"
                "• Hourly and 7-day forecast\n"
                "• AQI and rain warnings\n"
                "• Smart tips for clothing and outdoor plans\n\n"
                "Tap a menu button below to start 🚀"
            )
        return (
            f"✨ <b>Xush kelibsiz, {name}!</b>\n"
            "🌤 <b>@havomalumotbot</b> — kunlik ob-havo yordamchingiz\n\n"
            "• Joriy ob-havo\n"
            "• Soatlik va 7 kunlik prognoz\n"
            "• AQI va yomg'ir ogohlantirishlari\n"
            "• Kiyim va tashqi faoliyat bo'yicha aqlli tavsiyalar\n\n"
            "Boshlash uchun pastdagi menyudan tanlang 🚀"
        )

    async def send_welcome_sequence(message: Message, lang: str, name: str) -> None:
        if welcome_sticker_id:
            try:
                await message.answer_sticker(welcome_sticker_id)
            except Exception:
                pass
        base_card = welcome_card(lang, name)
        loading_frames = {
            LANG_UZ: [
                "🌤️ Ob-havo xizmati tayyorlanmoqda.",
                "🌤️ Ob-havo xizmati tayyorlanmoqda..",
                "🌤️ Ob-havo xizmati tayyorlanmoqda...",
            ],
            LANG_RU: [
                "🌤️ Готовим погодный сервис.",
                "🌤️ Готовим погодный сервис..",
                "🌤️ Готовим погодный сервис...",
            ],
            LANG_EN: [
                "🌤️ Preparing weather service.",
                "🌤️ Preparing weather service..",
                "🌤️ Preparing weather service...",
            ],
        }[lang]
        welcome_msg = await message.answer(loading_frames[0])
        for frame in loading_frames[1:]:
            await asyncio.sleep(0.55)
            await welcome_msg.edit_text(frame)
        await asyncio.sleep(0.35)
        await welcome_msg.edit_text(base_card, parse_mode=ParseMode.HTML)
        await message.answer(t(lang, "main_menu"), reply_markup=main_keyboard(lang))

    def help_text(lang: str) -> str:
        if lang == LANG_RU:
            return (
                "<b>📘 Как пользоваться ботом</b>\n\n"
                "1. Нажмите /start и выберите язык.\n"
                "2. Откройте <b>📍 Локация</b>:\n"
                "- отправьте геопозицию\n"
                "- или нажмите поиск города и введите название\n"
                "3. Откройте <b>🌤 Сейчас</b> для текущей погоды.\n"
                "4. Откройте <b>📊 Прогноз</b>:\n"
                "- <b>🕒 Почасовой</b>\n"
                "- <b>📅 7 дней</b>\n"
                "5. Откройте <b>🌫 AQI</b> для качества воздуха.\n"
                "6. В <b>⚙️ Настройки</b> можно:\n"
                "- изменить язык\n"
                "- включить/выключить напоминания\n"
                "7. В меню локации можно сохранить избранный город и быстро открыть его.\n\n"
                "<b>Команды:</b>\n"
                "/start - старт и главное меню\n"
                "/help - эта инструкция\n\n"
                "admin: @raxmv7"
            )
        if lang == LANG_EN:
            return (
                "<b>📘 How to use this bot</b>\n\n"
                "1. Send /start and choose language.\n"
                "2. Open <b>📍 Location</b>:\n"
                "- share your location\n"
                "- or search city manually\n"
                "3. Open <b>🌤 Current</b> for current weather.\n"
                "4. Open <b>📊 Forecast</b>:\n"
                "- <b>🕒 Hourly</b>\n"
                "- <b>📅 7 Days</b>\n"
                "5. Open <b>🌫 AQI</b> for air quality.\n"
                "6. In <b>⚙️ Settings</b> you can:\n"
                "- change language\n"
                "- turn reminders on/off\n"
                "7. In location menu you can save favorite city and quickly use it.\n\n"
                "<b>Commands:</b>\n"
                "/start - start and main menu\n"
                "/help - this guide\n\n"
                "admin: @raxmv7"
            )
        return (
            "<b>📘 Botdan foydalanish yo'riqnomasi</b>\n\n"
            "1. /start bosing va tilni tanlang.\n"
            "2. <b>📍 Lokatsiya</b> bo'limiga kiring:\n"
            "- geolokatsiya yuboring\n"
            "- yoki shaharni qo'lda qidiring\n"
            "3. Joriy ob-havo uchun <b>🌤 Hozir</b> ni oching.\n"
            "4. <b>📊 Prognoz</b> bo'limida:\n"
            "- <b>🕒 Soatlik</b>\n"
            "- <b>📅 7 kun</b>\n"
            "5. Havo sifati uchun <b>🌫 AQI</b> ni oching.\n"
            "6. <b>⚙️ Sozlamalar</b> bo'limida:\n"
            "- tilni o'zgartirish\n"
            "- eslatmalarni yoqish/o'chirish\n"
            "7. Lokatsiya menyusida sevimli shaharni saqlab tez tanlashingiz mumkin.\n\n"
            "<b>Komandalar:</b>\n"
            "/start - botni boshlash va asosiy menyu\n"
            "/help - ushbu yo'riqnoma\n\n"
            "admin: @raxmv7"
        )

    @router.message(CommandStart())
    async def start_cmd(message: Message, state: FSMContext) -> None:
        await db.ensure_user(message.from_user.id)
        lang = await get_user_lang(message.from_user.id)
        user = await db.get_user(message.from_user.id)
        if not user or not bool(user.get("language_chosen")):
            await state.set_state(FlowState.choosing_language)
            await message.answer(t(LANG_UZ, "choose_language"), reply_markup=language_keyboard())
            return
        await send_welcome_sequence(message, lang, message.from_user.first_name or "User")

    @router.message(Command("help"))
    async def help_cmd(message: Message) -> None:
        lang = await get_user_lang(message.from_user.id)
        await message.answer(help_text(lang), parse_mode=ParseMode.HTML)

    @router.message(Command("admin"))
    async def admin_cmd(message: Message) -> None:
        user_id = message.from_user.id
        username = (message.from_user.username or "").lower()
        is_admin = user_id in admin_ids or (username and username in admin_usernames)
        if not is_admin:
            await message.answer("⛔ Access denied")
            return
        stats = await db.get_admin_stats()
        text = (
            "<b>📊 Admin Panel</b>\n\n"
            f"👥 Total users: <b>{stats['total_users']}</b>\n"
            f"🟢 Active (24h): <b>{stats['active_24h']}</b>\n"
            f"🗓 Active (7d): <b>{stats['active_7d']}</b>\n\n"
            "🔔 Reminders enabled:\n"
            f"🌅 Morning: <b>{stats['reminder_morning']}</b>\n"
            f"☀️ Midday: <b>{stats['reminder_midday']}</b>\n"
            f"🌙 Evening: <b>{stats['reminder_evening']}</b>\n"
            f"✅ Any reminder: <b>{stats['any_reminder']}</b>"
        )
        await message.answer(text, parse_mode=ParseMode.HTML)

    @router.message(Command("myid"))
    async def myid_cmd(message: Message) -> None:
        username = f"@{message.from_user.username}" if message.from_user.username else "-"
        await message.answer(
            f"🆔 user_id: <b>{message.from_user.id}</b>\n"
            f"👤 username: <b>{username}</b>\n\n"
            "Admin env format:\n"
            "ADMIN_USER_IDS=123456789\n"
            "ADMIN_USERNAMES=raxmv7",
            parse_mode=ParseMode.HTML,
        )

    @router.message(FlowState.choosing_language)
    async def choose_lang(message: Message, state: FSMContext) -> None:
        existing = await db.get_user(message.from_user.id)
        code = detect_lang(message.text)
        if not code:
            await message.answer(t(LANG_UZ, "choose_language"), reply_markup=language_keyboard())
            return
        await db.set_language(message.from_user.id, code)
        await state.clear()
        if existing and bool(existing.get("language_chosen")):
            await message.answer(t(code, "language_changed"), reply_markup=main_keyboard(code))
            return
        await send_welcome_sequence(message, code, message.from_user.first_name or "User")

    @router.message(F.text.in_({"⚙️ Sozlamalar", "⚙️ Настройки", "⚙️ Settings"}))
    async def settings_menu(message: Message) -> None:
        lang = await get_user_lang(message.from_user.id)
        await message.answer(t(lang, "main_menu"), reply_markup=settings_keyboard(lang))

    @router.message(F.text.in_({"⚙️ Til", "⚙️ Язык", "⚙️ Language"}))
    async def language_menu(message: Message, state: FSMContext) -> None:
        await state.set_state(FlowState.choosing_language)
        lang = await get_user_lang(message.from_user.id)
        await message.answer(t(lang, "choose_language"), reply_markup=language_keyboard())

    @router.message(F.text.in_({"📍 Lokatsiya", "📍 Локация", "📍 Location"}))
    async def location_menu(message: Message, state: FSMContext) -> None:
        lang = await get_user_lang(message.from_user.id)
        await state.clear()
        await message.answer(t(lang, "ask_location"), reply_markup=location_keyboard(lang))

    @router.message(F.text.in_({"📊 Prognoz", "📊 Прогноз", "📊 Forecast"}))
    async def forecast_menu(message: Message) -> None:
        lang = await get_user_lang(message.from_user.id)
        await message.answer(t(lang, "main_menu"), reply_markup=forecast_keyboard(lang))

    @router.message(F.location)
    async def location_received(message: Message, state: FSMContext) -> None:
        lang = await get_user_lang(message.from_user.id)
        loc = message.location
        try:
            city = await weather.reverse_geocode(loc.latitude, loc.longitude)
            await db.set_location(message.from_user.id, city.name, city.lat, city.lon)
            await message.answer(t(lang, "location_saved"), reply_markup=main_keyboard(lang))
        except WeatherApiError:
            await message.answer(t(lang, "unknown_error"), reply_markup=main_keyboard(lang))
        finally:
            await state.clear()

    @router.message(F.text.in_({"🔎 Shahar qidirish", "🔎 Поиск города", "🔎 Search city"}))
    async def start_city_search(message: Message, state: FSMContext) -> None:
        lang = await get_user_lang(message.from_user.id)
        await state.set_state(FlowState.waiting_city)
        if lang == LANG_RU:
            await message.answer("Введите название города:")
        elif lang == LANG_EN:
            await message.answer("Type city name:")
        else:
            await message.answer("Shahar nomini yozing:")

    @router.message(FlowState.waiting_city, F.text)
    async def city_received(message: Message, state: FSMContext) -> None:
        lang = await get_user_lang(message.from_user.id)
        text = (message.text or "").strip()
        cancel_texts = {
            "⬅️ Orqaga",
            "⬅️ Назад",
            "⬅️ Back",
            "⭐ Sevimli shaharni ochish",
            "⭐ Открыть избранный город",
            "⭐ Use favorite city",
            "📍 Lokatsiya",
            "📍 Локация",
            "📍 Location",
            "🔎 Shahar qidirish",
            "🔎 Поиск города",
            "🔎 Search city",
        }
        if text in cancel_texts:
            await state.clear()
            if text in {"⭐ Sevimli shaharni ochish", "⭐ Открыть избранный город", "⭐ Use favorite city"}:
                user = await db.get_user(message.from_user.id)
                fav = (user or {}).get("favorite_city")
                if not fav:
                    await message.answer(t(lang, "no_favorite"), reply_markup=main_keyboard(lang))
                    return
                try:
                    city = await weather.geocode_city(fav)
                    await db.set_location(message.from_user.id, city.name, city.lat, city.lon)
                    await message.answer(f"✅ {city.name}", reply_markup=main_keyboard(lang))
                except WeatherApiError:
                    await message.answer(t(lang, "city_not_found"), reply_markup=main_keyboard(lang))
                return
            if text in {"📍 Lokatsiya", "📍 Локация", "📍 Location", "🔎 Shahar qidirish", "🔎 Поиск города", "🔎 Search city"}:
                await message.answer(t(lang, "ask_location"), reply_markup=location_keyboard(lang))
                return
            await message.answer(t(lang, "main_menu"), reply_markup=main_keyboard(lang))
            return
        try:
            city = await weather.geocode_city(text)
            await db.set_location(message.from_user.id, city.name, city.lat, city.lon)
            await message.answer(t(lang, "location_saved"), reply_markup=main_keyboard(lang))
        except WeatherApiError:
            await message.answer(t(lang, "city_not_found"), reply_markup=location_keyboard(lang))
            return
        await state.clear()

    @router.message(F.text.in_({"⭐ Sevimli qilib saqlash", "⭐ Сохранить в избранное", "⭐ Save favorite"}))
    async def save_favorite(message: Message) -> None:
        lang = await get_user_lang(message.from_user.id)
        user = await db.get_user(message.from_user.id)
        city = (user or {}).get("city_name")
        if not city:
            await message.answer(t(lang, "ask_location"), reply_markup=location_keyboard(lang))
            return
        await db.set_favorite_city(message.from_user.id, city)
        await message.answer(t(lang, "favorite_saved"), reply_markup=main_keyboard(lang))

    @router.message(F.text.in_({"⭐ Sevimli shaharni ochish", "⭐ Открыть избранный город", "⭐ Use favorite city"}))
    async def open_favorite(message: Message) -> None:
        lang = await get_user_lang(message.from_user.id)
        user = await db.get_user(message.from_user.id)
        fav = (user or {}).get("favorite_city")
        if not fav:
            await message.answer(t(lang, "no_favorite"), reply_markup=main_keyboard(lang))
            return
        try:
            city = await weather.geocode_city(fav)
            await db.set_location(message.from_user.id, city.name, city.lat, city.lon)
            await message.answer(f"✅ {city.name}", reply_markup=main_keyboard(lang))
        except WeatherApiError:
            await message.answer(t(lang, "city_not_found"), reply_markup=main_keyboard(lang))

    @router.message(F.text.in_({"🌤 Hozir", "🌤 Сейчас", "🌤 Current"}))
    async def show_current(message: Message) -> None:
        lang = await get_user_lang(message.from_user.id)
        user = await db.get_user(message.from_user.id)
        if not user or not await ensure_location_or_prompt(message, lang, user):
            return
        progress = await with_loading(message, lang)
        try:
            body = await render_current(user, lang)
            await progress.edit_text(body, parse_mode=ParseMode.HTML)
        except WeatherApiError:
            await progress.edit_text(t(lang, "unknown_error"))

    @router.message(F.text.in_({"🕒 Soatlik", "🕒 Почасовой", "🕒 Hourly"}))
    async def show_hourly(message: Message) -> None:
        lang = await get_user_lang(message.from_user.id)
        user = await db.get_user(message.from_user.id)
        if not user or not await ensure_location_or_prompt(message, lang, user):
            return
        progress = await with_loading(message, lang)
        try:
            body = await render_hourly(user, lang)
            await progress.edit_text(body, parse_mode=ParseMode.HTML)
        except WeatherApiError:
            await progress.edit_text(t(lang, "unknown_error"))

    @router.message(F.text.in_({"📅 7 kun", "📅 7 дней", "📅 7 Days"}))
    async def show_daily(message: Message) -> None:
        lang = await get_user_lang(message.from_user.id)
        user = await db.get_user(message.from_user.id)
        if not user or not await ensure_location_or_prompt(message, lang, user):
            return
        progress = await with_loading(message, lang)
        try:
            body = await render_daily(user, lang)
            await progress.edit_text(body, parse_mode=ParseMode.HTML)
        except WeatherApiError:
            await progress.edit_text(t(lang, "unknown_error"))

    @router.message(F.text.in_({"🌫 AQI"}))
    async def show_aqi(message: Message) -> None:
        lang = await get_user_lang(message.from_user.id)
        user = await db.get_user(message.from_user.id)
        if not user or not await ensure_location_or_prompt(message, lang, user):
            return
        progress = await with_loading(message, lang)
        try:
            body = await render_aqi(user, lang)
            await progress.edit_text(body, parse_mode=ParseMode.HTML)
        except WeatherApiError:
            await progress.edit_text(t(lang, "unknown_error"))

    @router.message(F.text.in_({"🔔 Eslatmalar", "🔔 Напоминания", "🔔 Reminders"}))
    async def reminders_menu(message: Message) -> None:
        lang = await get_user_lang(message.from_user.id)
        await message.answer(t(lang, "reminders_menu"), reply_markup=reminders_keyboard(lang))

    @router.message(F.text.in_({"🌅 Ertalab", "🌅 Утро", "🌅 Morning"}))
    async def toggle_morning(message: Message) -> None:
        await toggle_reminder(message, "morning")

    @router.message(F.text.in_({"☀️ Kunduzi", "☀️ День", "☀️ Midday"}))
    async def toggle_midday(message: Message) -> None:
        await toggle_reminder(message, "midday")

    @router.message(F.text.in_({"🌙 Kechqurun", "🌙 Вечер", "🌙 Evening"}))
    async def toggle_evening(message: Message) -> None:
        await toggle_reminder(message, "evening")

    async def toggle_reminder(message: Message, name: str) -> None:
        lang = await get_user_lang(message.from_user.id)
        user = await db.get_user(message.from_user.id)
        if not user or not user.get("city_name"):
            await message.answer(t(lang, "ask_location"), reply_markup=location_keyboard(lang))
            return
        key = f"reminder_{name}"
        enabled = not bool(user.get(key))
        await db.set_reminder(message.from_user.id, name, enabled)
        if lang == LANG_RU:
            txt = "✅ Включено" if enabled else "🚫 Выключено"
        elif lang == LANG_EN:
            txt = "✅ Enabled" if enabled else "🚫 Disabled"
        else:
            txt = "✅ Yoqildi" if enabled else "🚫 O'chirildi"
        await message.answer(txt, reply_markup=reminders_keyboard(lang))

    @router.message(F.text.in_({t(LANG_UZ, "back"), t(LANG_RU, "back"), t(LANG_EN, "back")}))
    async def back(message: Message, state: FSMContext) -> None:
        await state.clear()
        lang = await get_user_lang(message.from_user.id)
        await message.answer(t(lang, "main_menu"), reply_markup=main_keyboard(lang))

    @router.message(F.text)
    async def fallback_text(message: Message, state: FSMContext) -> None:
        if await state.get_state() == FlowState.waiting_city.state:
            return
        lang = await get_user_lang(message.from_user.id)
        await message.answer(t(lang, "main_menu"), reply_markup=main_keyboard(lang))

    return router

