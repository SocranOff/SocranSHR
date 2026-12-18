from aiogram.types import (
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    KeyboardButton,
    ReplyKeyboardMarkup,
)

CREATE = "🔗 Сократить ссылку"
LIST = "📂 Мои ссылки"
HELP = "ℹ️ Помощь"
SKIP = "Пропустить"
CANCEL = "Отмена"


def reply(*labels):
    return ReplyKeyboardMarkup(
        keyboard=[[KeyboardButton(text=label)] for label in labels],
        resize_keyboard=True,
    )


menu = reply(CREATE, LIST, HELP)


def button(text, action):
    return InlineKeyboardButton(text=text, callback_data=action)


def links_keyboard(result):
    rows = []
    page = result["page"]
    pages = result["pages"]
    for link in result["items"]:
        key = f"{link['id']}:{link['short_code']}:{page}"
        rows.append([button(link["title"], "open:" + key)])
    navigation = []
    if page > 1:
        navigation.append(button("◀️", f"page:{page - 1}"))
    navigation.append(button(f"{page}/{pages}", "noop"))
    if page < pages:
        navigation.append(button("▶️", f"page:{page + 1}"))
    rows.append(navigation)
    return InlineKeyboardMarkup(inline_keyboard=rows)


def card(key):
    page = key.split(":")[-1]
    return InlineKeyboardMarkup(inline_keyboard=[
        [button("✏️ Переименовать", "rename:" + key)],
        [button("🗑 Удалить", "ask:" + key)],
        [button("⬅️ Назад", "page:" + page)],
    ])


def confirm(key):
    return InlineKeyboardMarkup(inline_keyboard=[[
        button("Да, удалить", "delete:" + key),
        button(CANCEL, "open:" + key),
    ]])
