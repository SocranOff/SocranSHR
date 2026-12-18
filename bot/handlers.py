import asyncio
import logging
from datetime import date
from html import escape

from aiogram import F, Router
from aiogram.exceptions import TelegramAPIError, TelegramBadRequest
from aiogram.filters import Command, CommandStart, ExceptionTypeFilter
from aiogram.fsm.context import FSMContext
from aiogram.types import BufferedInputFile, CallbackQuery, ErrorEvent, Message

from bot import keyboards as kb
from bot.api_client import ApiError, request
from bot.charts import make_chart
from bot.states import Form
from server.schemas import TITLE_LIMIT, valid_url

router = Router()
LIST_PROMPT = f"{kb.LIST}\n\nНажмите на название ссылки, чтобы увидеть график переходов."
router.message.filter(F.chat.type == "private")
router.callback_query.filter(F.message.chat.type == "private")


@router.error(ExceptionTypeFilter(ApiError))
async def api_error(event: ErrorEvent, state: FSMContext):
    await state.clear()
    message = event.update.message or event.update.callback_query.message
    await message.answer(str(event.exception), reply_markup=kb.menu)


@router.message(CommandStart())
async def start(message: Message, state: FSMContext):
    await state.clear()
    await message.answer(
        "Привет! Я Socran — бот для сокращения ссылок и просмотра статистики "
        "переходов.\n\nОтправьте мне длинную ссылку, и я сделаю её короче.\n\n"
        "🔗 Сокращайте ссылки\n📂 Управляйте своими ссылками\n"
        "📊 Следите за переходами",
        reply_markup=kb.menu,
    )


@router.message(Command("cancel"))
@router.message(F.text == kb.CANCEL)
async def cancel(message: Message, state: FSMContext):
    await state.clear()
    await message.answer("Действие отменено.", reply_markup=kb.menu)


@router.message(F.text == kb.HELP)
async def help_message(message: Message, state: FSMContext):
    await state.clear()
    await message.answer(
        "Отправьте адрес с http:// или https://. Введите название или нажмите "
        "«Пропустить», чтобы использовать домен.\n\nВ разделе «Мои ссылки» "
        "выберите название, чтобы увидеть график, переименовать или удалить "
        "ссылку. Каждый переход учитывается отдельно. Даты указаны по "
        "времени Перми.\n\nДля отмены используйте /cancel.",
        reply_markup=kb.menu,
    )


@router.message(F.text == kb.CREATE)
async def begin(message: Message, state: FSMContext):
    await state.clear()
    await state.set_state(Form.url)
    await message.answer("Отправьте ссылку, которую хотите сократить.",
                         reply_markup=kb.reply(kb.CANCEL))


async def show_list(message, user_id, page=1, edit=False):
    result = await request("GET", user_id, page=page)
    if not result["items"]:
        await message.answer("У вас пока нет ссылок. Отправьте адрес для сокращения.",
                             reply_markup=kb.menu)
    elif edit:
        await message.edit_text(LIST_PROMPT, reply_markup=kb.links_keyboard(result))
    else:
        await message.answer(LIST_PROMPT, reply_markup=kb.links_keyboard(result))


@router.message(F.text == kb.LIST)
async def my_links(message: Message, state: FSMContext):
    await state.clear()
    await show_list(message, message.from_user.id)


def day_word(days):
    if 11 <= days % 100 <= 14:
        return "дней"
    if days % 10 == 1:
        return "день"
    if 2 <= days % 10 <= 4:
        return "дня"
    return "дней"


async def show_card(message, user_id, key):
    link_id, code, page = key.split(":")
    link = await request("GET", user_id, f"/{link_id}", code=code)
    stats = await request("GET", user_id, f"/{link_id}/stats", code=code)
    daily = stats["daily"]
    created = date.fromisoformat(min(daily))
    days = len(daily)
    url = escape(link["original_url"])
    if len(link["original_url"]) > 500:
        url = f'<a href="{url}">Открыть исходную страницу</a>'
    caption = (
        f"🔗 {escape(link['title'])}\n\nКороткая ссылка:\n{escape(link['short_url'])}\n\n"
        f"Исходная ссылка:\n{url}\n\n📅 Дата создания: {created:%d.%m.%Y}\n"
        f"🕒 Существует: {days} {day_word(days)}\n"
        f"👆 Всего переходов: {stats['total']}"
    )
    try:
        image = await asyncio.to_thread(make_chart, daily)
    except Exception as error:
        logging.error("Ошибка построения графика: %s", type(error).__name__)
        await message.answer("Не удалось построить график. Откройте ссылку ещё раз.")
        return

    await send_chart(message, image, caption, stats["total"], key)


async def send_chart(message, image, caption, total, key):
    keyboard = kb.card(key)
    try:
        await message.answer_photo(
            BufferedInputFile(image, filename="stats.png"),
            caption=caption, parse_mode="HTML", reply_markup=keyboard,
        )
        return
    except TelegramAPIError as error:
        logging.warning("Ошибка отправки фото: %s", type(error).__name__)

    try:
        await message.answer_document(
            BufferedInputFile(image, filename="stats.png"),
            caption=f"Динамика переходов. Всего переходов: {total}",
            reply_markup=keyboard,
        )
    except TelegramAPIError as error:
        logging.error("Ошибка отправки PNG: %s", type(error).__name__)
        await message.answer("Не удалось отправить график. Попробуйте ещё раз.")


@router.callback_query()
async def buttons(callback: CallbackQuery, state: FSMContext):
    action, _, key = callback.data.partition(":")
    try:
        await callback.answer("Строю график…" if action == "open" else None)
    except TelegramBadRequest:
        logging.warning("Telegram не принял подтверждение нажатия.")
    if action == "noop":
        return
    message = callback.message
    user_id = callback.from_user.id
    if await state.get_state():
        await state.clear()
        await message.answer("Ввод отменён.", reply_markup=kb.menu)
    is_list = message.text in (kb.LIST, LIST_PROMPT)
    if action == "page":
        await show_list(message, user_id, int(key), edit=is_list)
    elif action == "open":
        if not is_list:
            await message.edit_reply_markup(reply_markup=None)
        await show_card(message, user_id, key)
    elif action == "rename":
        await state.set_state(Form.rename)
        await state.update_data(key=key)
        await message.answer("Введите новое название ссылки.",
                             reply_markup=kb.reply(kb.CANCEL))
    elif action == "ask":
        await message.answer("Вы действительно хотите удалить ссылку?",
                             reply_markup=kb.confirm(key))
    elif action == "delete":
        link_id, code, page = key.split(":")
        await request("DELETE", user_id, f"/{link_id}", code=code)
        await message.edit_text("Ссылка удалена.")
        await show_list(message, user_id, int(page))


@router.message(Form.rename)
@router.message(Form.title)
async def receive_title(message: Message, state: FSMContext):
    title = (message.text or "").strip()
    if not title or len(title) > TITLE_LIMIT:
        await message.answer(f"Введите название от 1 до {TITLE_LIMIT} символов.")
        return
    user_id = message.from_user.id
    data = await state.get_data()
    if await state.get_state() == Form.rename.state:
        key = data["key"]
        link_id, code, page = key.split(":")
        await request("PATCH", user_id, f"/{link_id}", code=code, title=title)
        await state.clear()
        await message.answer("Название изменено.", reply_markup=kb.menu)
        await show_card(message, user_id, key)
        return

    if title == kb.SKIP:
        title = None
    link = await request("POST", user_id, original_url=data["url"], title=title)
    await state.clear()
    await message.answer(
        f"✅ Ссылка успешно создана!\n\nНазвание: {link['title']}\n\n"
        f"🔗 {link['short_url']}", reply_markup=kb.menu,
    )


@router.message()
async def receive_url(message: Message, state: FSMContext):
    url = (message.text or "").strip()
    if not valid_url(url):
        await message.answer("Проверьте адрес. Пример ссылки: https://example.com")
        return
    await state.update_data(url=url)
    await state.set_state(Form.title)
    await message.answer("Введите название ссылки или пропустите этот шаг.",
                         reply_markup=kb.reply(kb.SKIP, kb.CANCEL))
