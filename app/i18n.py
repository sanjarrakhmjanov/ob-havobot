from typing import Dict


LANG_UZ = "uz"
LANG_RU = "ru"
LANG_EN = "en"
SUPPORTED_LANGS = (LANG_UZ, LANG_RU, LANG_EN)


MESSAGES: Dict[str, Dict[str, str]] = {
    "choose_language": {
        LANG_UZ: "Tilni tanlang:",
        LANG_RU: "Выберите язык:",
        LANG_EN: "Choose language:",
    },
    "welcome": {
        LANG_UZ: (
            "Assalomu alaykum, {name}! 🌤\n"
            "Men @havomalumotbot — aniq ob-havo yordamchisi.\n"
            "Istalgan payt joriy ob-havo va prognozni oling."
        ),
        LANG_RU: (
            "Здравствуйте, {name}! 🌤\n"
            "Я @havomalumotbot — точный погодный помощник.\n"
            "Получайте текущую погоду и прогноз в любое время."
        ),
        LANG_EN: (
            "Welcome, {name}! 🌤\n"
            "I am @havomalumotbot — your accurate weather assistant.\n"
            "Get current weather and forecast anytime."
        ),
    },
    "loading": {
        LANG_UZ: "⏳ Ma'lumot yuklanmoqda...",
        LANG_RU: "⏳ Загружаю данные...",
        LANG_EN: "⏳ Loading weather data...",
    },
    "main_menu": {
        LANG_UZ: "Asosiy menyu:",
        LANG_RU: "Главное меню:",
        LANG_EN: "Main menu:",
    },
    "ask_location": {
        LANG_UZ: "📍 Lokatsiya yuboring yoki shahar nomini yozing.",
        LANG_RU: "📍 Отправьте геолокацию или введите название города.",
        LANG_EN: "📍 Share location or type city name.",
    },
    "city_not_found": {
        LANG_UZ: "Shahar topilmadi. Qayta urinib ko'ring.",
        LANG_RU: "Город не найден. Попробуйте снова.",
        LANG_EN: "City not found. Try again.",
    },
    "unknown_error": {
        LANG_UZ: "Xatolik yuz berdi. Keyinroq qayta urinib ko'ring.",
        LANG_RU: "Произошла ошибка. Попробуйте позже.",
        LANG_EN: "Something went wrong. Please try again later.",
    },
    "location_saved": {
        LANG_UZ: "✅ Lokatsiya saqlandi.",
        LANG_RU: "✅ Локация сохранена.",
        LANG_EN: "✅ Location saved.",
    },
    "favorite_saved": {
        LANG_UZ: "⭐ Sevimli shahar saqlandi.",
        LANG_RU: "⭐ Избранный город сохранен.",
        LANG_EN: "⭐ Favorite city saved.",
    },
    "no_favorite": {
        LANG_UZ: "Sevimli shahar yo'q.",
        LANG_RU: "Избранного города нет.",
        LANG_EN: "No favorite city set.",
    },
    "reminders_menu": {
        LANG_UZ: "🔔 Eslatmalar sozlamasi:",
        LANG_RU: "🔔 Настройки напоминаний:",
        LANG_EN: "🔔 Reminder settings:",
    },
    "back": {
        LANG_UZ: "⬅️ Orqaga",
        LANG_RU: "⬅️ Назад",
        LANG_EN: "⬅️ Back",
    },
    "language_changed": {
        LANG_UZ: "✅ Til o'zgartirildi.",
        LANG_RU: "✅ Язык изменен.",
        LANG_EN: "✅ Language updated.",
    },
    "rain_warning": {
        LANG_UZ: "☔ Bugun soyabon oling.",
        LANG_RU: "☔ Сегодня возьмите зонт.",
        LANG_EN: "☔ Carry an umbrella today.",
    },
    "outdoor_good": {
        LANG_UZ: "🌿 Tashqarida sayr qilish uchun yaxshi kun.",
        LANG_RU: "🌿 Хороший день для прогулки.",
        LANG_EN: "🌿 Good day for outdoor activity.",
    },
}


def t(lang: str, key: str, **kwargs: str) -> str:
    pack = MESSAGES.get(key, {})
    val = pack.get(lang) or pack.get(LANG_UZ) or key
    return val.format(**kwargs)


def aqi_label(aqi: int, lang: str) -> str:
    labels = {
        LANG_UZ: {
            1: "Yaxshi",
            2: "Qoniqarli",
            3: "O'rtacha",
            4: "Yomon",
            5: "Juda yomon",
        },
        LANG_RU: {
            1: "Хорошо",
            2: "Удовлетворительно",
            3: "Умеренно",
            4: "Плохо",
            5: "Очень плохо",
        },
        LANG_EN: {
            1: "Good",
            2: "Fair",
            3: "Moderate",
            4: "Poor",
            5: "Very poor",
        },
    }
    return labels.get(lang, labels[LANG_UZ]).get(aqi, "N/A")
