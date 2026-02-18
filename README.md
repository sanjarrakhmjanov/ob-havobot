# @havomalumotbot

Professional, modern, and fast Telegram weather assistant focused only on weather workflows for daily use.

## Features

- 3 languages: Uzbek (default), Russian, English
- Clean onboarding with language selection
- Current weather:
  - Temperature
  - Feels like
  - Condition
  - Humidity
  - Wind speed
  - Pressure
  - Visibility
  - Sunrise and sunset
- Forecast:
  - Hourly forecast
  - 7-day forecast
- Rain and severe alert visibility
- Air quality (AQI) with short explanation
- Smart suggestions (umbrella, clothing, outdoor)
- Location flow:
  - Telegram location share
  - Manual city search
  - Save favorite city
  - Remember last city
- Reminders:
  - Morning
  - Midday
  - Evening
- Admin panel:
  - `/admin` (restricted by `ADMIN_USER_IDS`)
  - Total users
  - Active users (24h, 7d)
  - Reminder enabled counts
- Minimal UI:
  - Max 5 buttons per menu
  - Back buttons
  - Loading via message editing

## Tech Stack

- Python 3.11+
- aiogram 3
- httpx
- aiosqlite
- APScheduler

## Setup

1. Create and activate virtual environment.
2. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
3. Create `.env` from `.env.example` and fill:
   - `TELEGRAM_BOT_TOKEN`
   - `OPENWEATHER_API_KEY`
   - `ADMIN_USER_IDS` (optional, comma-separated Telegram numeric IDs)
4. Run:
   ```bash
   python bot.py
   ```

## Notes

- API providers:
  - OpenWeatherMap (current, forecast, air pollution)
  - Open-Meteo (7-day daily forecast fallback)
- Reminders are intentionally simple and non-spammy.
- Bot keeps data in local SQLite (`weather_bot.db`).
