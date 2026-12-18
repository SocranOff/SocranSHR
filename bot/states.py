from aiogram.fsm.state import State, StatesGroup


class Form(StatesGroup):
    url = State()
    title = State()
    rename = State()
