from aiogram.types import KeyboardButton, ReplyKeyboardMarkup

from app.i18n import LANG_EN, LANG_RU, LANG_UZ, t


LANG_LABELS = {
    LANG_UZ: "🇺🇿 O'zbek",
    LANG_RU: "🇷🇺 Русский",
    LANG_EN: "🇬🇧 English",
}


def language_keyboard() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text=LANG_LABELS[LANG_UZ]), KeyboardButton(text=LANG_LABELS[LANG_RU])],
            [KeyboardButton(text=LANG_LABELS[LANG_EN])],
        ],
        resize_keyboard=True,
        is_persistent=True,
    )


def main_keyboard(lang: str) -> ReplyKeyboardMarkup:
    if lang == LANG_RU:
        buttons = [
            [KeyboardButton(text="🌤 Сейчас"), KeyboardButton(text="📊 Прогноз")],
            [KeyboardButton(text="🌫 AQI"), KeyboardButton(text="📍 Локация")],
            [KeyboardButton(text="⚙️ Настройки")],
        ]
    elif lang == LANG_EN:
        buttons = [
            [KeyboardButton(text="🌤 Current"), KeyboardButton(text="📊 Forecast")],
            [KeyboardButton(text="🌫 AQI"), KeyboardButton(text="📍 Location")],
            [KeyboardButton(text="⚙️ Settings")],
        ]
    else:
        buttons = [
            [KeyboardButton(text="🌤 Hozir"), KeyboardButton(text="📊 Prognoz")],
            [KeyboardButton(text="🌫 AQI"), KeyboardButton(text="📍 Lokatsiya")],
            [KeyboardButton(text="⚙️ Sozlamalar")],
        ]
    return ReplyKeyboardMarkup(keyboard=buttons, resize_keyboard=True, is_persistent=True)


def location_keyboard(lang: str) -> ReplyKeyboardMarkup:
    share_text = {
        LANG_UZ: "📍 Joylashuvni yuborish",
        LANG_RU: "📍 Отправить геопозицию",
        LANG_EN: "📍 Share location",
    }[lang]
    search_text = {
        LANG_UZ: "🔎 Shahar qidirish",
        LANG_RU: "🔎 Поиск города",
        LANG_EN: "🔎 Search city",
    }[lang]
    favorite_text = {
        LANG_UZ: "⭐ Sevimli qilib saqlash",
        LANG_RU: "⭐ Сохранить в избранное",
        LANG_EN: "⭐ Save favorite",
    }[lang]
    use_favorite_text = {
        LANG_UZ: "⭐ Sevimli shaharni ochish",
        LANG_RU: "⭐ Открыть избранный город",
        LANG_EN: "⭐ Use favorite city",
    }[lang]
    back_text = t(lang, "back")
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text=share_text, request_location=True)],
            [KeyboardButton(text=search_text), KeyboardButton(text=favorite_text)],
            [KeyboardButton(text=use_favorite_text)],
            [KeyboardButton(text=back_text)],
        ],
        resize_keyboard=True,
        is_persistent=True,
    )


def reminders_keyboard(lang: str) -> ReplyKeyboardMarkup:
    if lang == LANG_RU:
        rows = [
            [KeyboardButton(text="🌅 Утро"), KeyboardButton(text="☀️ День"), KeyboardButton(text="🌙 Вечер")],
            [KeyboardButton(text=t(lang, "back"))],
        ]
    elif lang == LANG_EN:
        rows = [
            [KeyboardButton(text="🌅 Morning"), KeyboardButton(text="☀️ Midday"), KeyboardButton(text="🌙 Evening")],
            [KeyboardButton(text=t(lang, "back"))],
        ]
    else:
        rows = [
            [KeyboardButton(text="🌅 Ertalab"), KeyboardButton(text="☀️ Kunduzi"), KeyboardButton(text="🌙 Kechqurun")],
            [KeyboardButton(text=t(lang, "back"))],
        ]
    return ReplyKeyboardMarkup(keyboard=rows, resize_keyboard=True, is_persistent=True)


def forecast_keyboard(lang: str) -> ReplyKeyboardMarkup:
    if lang == LANG_RU:
        rows = [
            [KeyboardButton(text="🕒 Почасовой"), KeyboardButton(text="📅 7 дней")],
            [KeyboardButton(text=t(lang, "back"))],
        ]
    elif lang == LANG_EN:
        rows = [
            [KeyboardButton(text="🕒 Hourly"), KeyboardButton(text="📅 7 Days")],
            [KeyboardButton(text=t(lang, "back"))],
        ]
    else:
        rows = [
            [KeyboardButton(text="🕒 Soatlik"), KeyboardButton(text="📅 7 kun")],
            [KeyboardButton(text=t(lang, "back"))],
        ]
    return ReplyKeyboardMarkup(keyboard=rows, resize_keyboard=True, is_persistent=True)


def settings_keyboard(lang: str) -> ReplyKeyboardMarkup:
    if lang == LANG_RU:
        rows = [
            [KeyboardButton(text="⚙️ Язык"), KeyboardButton(text="🔔 Напоминания")],
            [KeyboardButton(text=t(lang, "back"))],
        ]
    elif lang == LANG_EN:
        rows = [
            [KeyboardButton(text="⚙️ Language"), KeyboardButton(text="🔔 Reminders")],
            [KeyboardButton(text=t(lang, "back"))],
        ]
    else:
        rows = [
            [KeyboardButton(text="⚙️ Til"), KeyboardButton(text="🔔 Eslatmalar")],
            [KeyboardButton(text=t(lang, "back"))],
        ]
    return ReplyKeyboardMarkup(keyboard=rows, resize_keyboard=True, is_persistent=True)
