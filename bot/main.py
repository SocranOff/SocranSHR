import asyncio

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties

from bot.handlers import router
from config import BOT_TOKEN


async def main(handle_signals=True):
    if not BOT_TOKEN or BOT_TOKEN == "YOUR_BOT_TOKEN":
        raise SystemExit("Укажите BOT_TOKEN в config.py.")
    defaults = DefaultBotProperties(link_preview_is_disabled=True)
    bot = Bot(BOT_TOKEN, default=defaults)
    dispatcher = Dispatcher()
    dispatcher.include_router(router)
    await dispatcher.start_polling(bot, handle_signals=handle_signals)


if __name__ == "__main__":
    asyncio.run(main())
