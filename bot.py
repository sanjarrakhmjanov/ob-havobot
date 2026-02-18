import asyncio
import logging

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.types import BotCommand
from apscheduler.schedulers.asyncio import AsyncIOScheduler

from app.config import get_settings
from app.db import Database
from app.handlers import create_router
from app.reminders import reminder_tick
from app.weather_api import OpenWeatherClient


async def main() -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
    )
    settings = get_settings()

    db = Database(settings.database_path)
    await db.init()

    weather = OpenWeatherClient(settings.openweather_api_key)
    bot = Bot(
        token=settings.telegram_bot_token,
        default=DefaultBotProperties(parse_mode=ParseMode.HTML),
    )
    await bot.set_my_commands(
        commands=[
            BotCommand(command="start", description="Start bot"),
            BotCommand(command="help", description="How to use"),
        ]
    )
    await bot.set_my_commands(
        commands=[
            BotCommand(command="start", description="Botni boshlash"),
            BotCommand(command="help", description="Foydalanish yo'riqnomasi"),
        ],
        language_code="uz",
    )
    await bot.set_my_commands(
        commands=[
            BotCommand(command="start", description="Запуск бота"),
            BotCommand(command="help", description="Как пользоваться"),
        ],
        language_code="ru",
    )
    await bot.set_my_commands(
        commands=[
            BotCommand(command="start", description="Start bot"),
            BotCommand(command="help", description="How to use"),
        ],
        language_code="en",
    )
    dp = Dispatcher()
    dp.include_router(create_router(db, weather))

    scheduler = AsyncIOScheduler()
    scheduler.add_job(
        reminder_tick,
        trigger="interval",
        minutes=1,
        kwargs={"bot": bot, "db": db, "weather": weather},
        max_instances=1,
        coalesce=True,
    )
    scheduler.start()

    try:
        await dp.start_polling(bot)
    finally:
        scheduler.shutdown(wait=False)
        await weather.close()
        await bot.session.close()


if __name__ == "__main__":
    asyncio.run(main())
