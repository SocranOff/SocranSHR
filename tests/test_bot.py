import asyncio
from unittest.mock import AsyncMock

from aiogram import Bot, Dispatcher
from aiogram.exceptions import TelegramBadRequest
from aiogram.types import Update

from bot import api_client
from bot.handlers import router


def test_bot_flow(server, monkeypatch):
    monkeypatch.setattr(api_client, "API_URL", server)
    monkeypatch.setattr(api_client, "API_KEY", "test-key")
    asyncio.run(run_dialog())


async def run_dialog():
    bot = Bot("123456:TEST")
    bot.session = AsyncMock()
    dispatcher = Dispatcher()
    dispatcher.include_router(router)
    user = {"id": 42, "is_bot": False, "first_name": "Анна"}

    async def send(text="", callback=None):
        message = {
            "message_id": 1, "date": 1700000000, "from": user,
            "chat": {"id": 42, "type": "private"}, "text": text,
        }
        if callback:
            update = Update(update_id=1, callback_query={
                "id": "1", "from": user, "chat_instance": "1",
                "data": callback, "message": message,
            })
        else:
            update = Update(update_id=1, message=message)
        await dispatcher.feed_update(bot, update)
        return bot.session.call_args.args[1]

    assert "Socran" in (await send("/start")).text
    assert "времени Перми" in (await send("ℹ️ Помощь")).text
    await send("🔗 Сократить ссылку")
    assert "отменено" in (await send("Отмена")).text
    assert "название" in (await send("https://example.com")).text
    assert "example.com" in (await send("Пропустить")).text
    listing = await send("📂 Мои ссылки")
    key = listing.reply_markup.inline_keyboard[0][0].callback_data
    card = await send(listing.text, key)
    assert "Всего переходов: 0" in card.caption
    assert card.photo.data.startswith(b"\x89PNG")
    bot.session.side_effect = [
        True, TelegramBadRequest(method=card, message="photo rejected"), True
    ]
    fallback = await send(listing.text, key)
    bot.session.side_effect = None
    assert fallback.document.data.startswith(b"\x89PNG")
    assert fallback.reply_markup == card.reply_markup
    buttons = card.reply_markup.inline_keyboard
    await send(callback=buttons[0][0].callback_data)
    assert "Сайт" in (await send("Сайт")).caption
    question = await send(callback=buttons[1][0].callback_data)
    yes = question.reply_markup.inline_keyboard[0][0].callback_data
    assert "пока нет" in (await send(callback=yes)).text
