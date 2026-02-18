from datetime import datetime, timezone

from app.i18n import LANG_EN, LANG_RU, t


def fmt_time(ts: int, offset_sec: int = 0) -> str:
    dt = datetime.fromtimestamp(ts + offset_sec, tz=timezone.utc)
    return dt.strftime("%H:%M")


def human_condition(desc: str) -> str:
    return desc.capitalize()


def localize_condition(desc: str, lang: str) -> str:
    key = (desc or "").strip().lower()
    mapping = {
        "clear sky": {"uz": "ochiq osmon", "ru": "ясное небо", "en": "clear sky"},
        "mainly clear": {"uz": "asosan ochiq", "ru": "преимущественно ясно", "en": "mainly clear"},
        "few clouds": {"uz": "kam bulutli", "ru": "малооблачно", "en": "few clouds"},
        "scattered clouds": {"uz": "tarqoq bulutlar", "ru": "рассеянные облака", "en": "scattered clouds"},
        "broken clouds": {"uz": "bulutli", "ru": "облачно", "en": "broken clouds"},
        "overcast clouds": {"uz": "to'liq bulutli", "ru": "пасмурно", "en": "overcast clouds"},
        "partly cloudy": {"uz": "qisman bulutli", "ru": "переменная облачность", "en": "partly cloudy"},
        "overcast": {"uz": "to'liq bulutli", "ru": "пасмурно", "en": "overcast"},
        "mist": {"uz": "tuman", "ru": "дымка", "en": "mist"},
        "fog": {"uz": "quyuq tuman", "ru": "туман", "en": "fog"},
        "depositing rime fog": {"uz": "qirovli tuman", "ru": "изморозевый туман", "en": "depositing rime fog"},
        "haze": {"uz": "xiralik", "ru": "мгла", "en": "haze"},
        "drizzle": {"uz": "mayda yomg'ir", "ru": "морось", "en": "drizzle"},
        "light drizzle": {"uz": "yengil mayda yomg'ir", "ru": "слабая морось", "en": "light drizzle"},
        "moderate drizzle": {"uz": "o'rtacha mayda yomg'ir", "ru": "умеренная морось", "en": "moderate drizzle"},
        "dense drizzle": {"uz": "kuchli mayda yomg'ir", "ru": "сильная морось", "en": "dense drizzle"},
        "light freezing drizzle": {"uz": "yengil muzli yomg'ir", "ru": "слабая ледяная морось", "en": "light freezing drizzle"},
        "dense freezing drizzle": {"uz": "kuchli muzli yomg'ir", "ru": "сильная ледяная морось", "en": "dense freezing drizzle"},
        "slight rain": {"uz": "yengil yomg'ir", "ru": "слабый дождь", "en": "slight rain"},
        "light rain": {"uz": "yengil yomg'ir", "ru": "небольшой дождь", "en": "light rain"},
        "moderate rain": {"uz": "o'rtacha yomg'ir", "ru": "умеренный дождь", "en": "moderate rain"},
        "heavy rain": {"uz": "kuchli yomg'ir", "ru": "сильный дождь", "en": "heavy rain"},
        "very heavy rain": {"uz": "juda kuchli yomg'ir", "ru": "очень сильный дождь", "en": "very heavy rain"},
        "rain": {"uz": "yomg'ir", "ru": "дождь", "en": "rain"},
        "light freezing rain": {"uz": "yengil muzli yomg'ir", "ru": "слабый ледяной дождь", "en": "light freezing rain"},
        "heavy freezing rain": {"uz": "kuchli muzli yomg'ir", "ru": "сильный ледяной дождь", "en": "heavy freezing rain"},
        "slight rain showers": {"uz": "yengil jala", "ru": "слабый ливень", "en": "slight rain showers"},
        "moderate rain showers": {"uz": "o'rtacha jala", "ru": "умеренный ливень", "en": "moderate rain showers"},
        "violent rain showers": {"uz": "kuchli jala", "ru": "сильный ливень", "en": "violent rain showers"},
        "shower rain": {"uz": "jala", "ru": "ливень", "en": "shower rain"},
        "ragged shower rain": {"uz": "uzilib-uzilib yog'adigan jala", "ru": "прерывистый ливень", "en": "ragged shower rain"},
        "light intensity shower rain": {"uz": "yengil jala", "ru": "слабый ливень", "en": "light intensity shower rain"},
        "heavy intensity shower rain": {"uz": "kuchli jala", "ru": "сильный ливень", "en": "heavy intensity shower rain"},
        "sleet": {"uz": "qor-yomg'ir", "ru": "дождь со снегом", "en": "sleet"},
        "slight snow": {"uz": "yengil qor", "ru": "слабый снег", "en": "slight snow"},
        "light snow": {"uz": "yengil qor", "ru": "небольшой снег", "en": "light snow"},
        "moderate snow": {"uz": "o'rtacha qor", "ru": "умеренный снег", "en": "moderate snow"},
        "heavy snow": {"uz": "kuchli qor", "ru": "сильный снег", "en": "heavy snow"},
        "snow grains": {"uz": "qor donalari", "ru": "снежная крупа", "en": "snow grains"},
        "slight snow showers": {"uz": "yengil qor yog'ishi", "ru": "слабый снегопад", "en": "slight snow showers"},
        "heavy snow showers": {"uz": "kuchli qor yog'ishi", "ru": "сильный снегопад", "en": "heavy snow showers"},
        "snow": {"uz": "qor", "ru": "снег", "en": "snow"},
        "thunderstorm": {"uz": "momaqaldiroq", "ru": "гроза", "en": "thunderstorm"},
        "ragged thunderstorm": {"uz": "tarqoq momaqaldiroq", "ru": "прерывистая гроза", "en": "ragged thunderstorm"},
        "thunderstorm with rain": {"uz": "yomg'irli momaqaldiroq", "ru": "гроза с дождем", "en": "thunderstorm with rain"},
        "thunderstorm with light rain": {"uz": "yengil yomg'irli momaqaldiroq", "ru": "гроза с небольшим дождем", "en": "thunderstorm with light rain"},
        "thunderstorm with heavy rain": {"uz": "kuchli yomg'irli momaqaldiroq", "ru": "гроза с сильным дождем", "en": "thunderstorm with heavy rain"},
        "thunderstorm with slight hail": {
            "uz": "do'l bilan momaqaldiroq",
            "ru": "гроза с небольшим градом",
            "en": "thunderstorm with slight hail",
        },
        "thunderstorm with heavy hail": {
            "uz": "kuchli do'l bilan momaqaldiroq",
            "ru": "гроза с сильным градом",
            "en": "thunderstorm with heavy hail",
        },
        "unknown": {"uz": "noma'lum", "ru": "неизвестно", "en": "unknown"},
    }
    localized = mapping.get(key, {}).get(lang)
    if not localized:
        if lang == LANG_RU:
            return "Неизвестно"
        if lang == "uz":
            return "Noma'lum"
        return human_condition(key)
    return human_condition(localized)


def localize_weekday(dt: datetime, lang: str) -> str:
    idx = dt.weekday()  # 0=Mon ... 6=Sun
    names = {
        "uz": ["Du", "Se", "Cho", "Pa", "Ju", "Sha", "Yak"],
        "ru": ["Пн", "Вт", "Ср", "Чт", "Пт", "Сб", "Вс"],
        "en": ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"],
    }
    return names.get(lang, names["uz"])[idx]


def smart_tip(lang: str, rain_prob: float, temp: float) -> str:
    if rain_prob >= 0.45:
        return t(lang, "rain_warning")
    if temp <= 5:
        if lang == LANG_RU:
            return "🧥 Оденьтесь теплее сегодня."
        if lang == LANG_EN:
            return "🧥 Dress warmly today."
        return "🧥 Bugun issiqroq kiying."
    if temp >= 30:
        if lang == LANG_RU:
            return "🧢 Пейте больше воды и избегайте солнца."
        if lang == LANG_EN:
            return "🧢 Stay hydrated and avoid direct sun."
        return "🧢 Ko'proq suv iching va quyoshdan ehtiyot bo'ling."
    return t(lang, "outdoor_good")
