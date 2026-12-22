import asyncio
import json
import os
from aiogram import Bot, Dispatcher, F
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import Message
from dotenv import load_dotenv
# Бот токенін орта айнымалысынан немесе тікелей осында көрсетіңіз
load_dotenv()
TOKEN = os.getenv("BOT_TOKEN")
DATA_FILE = os.getenv("DATA_FILE") or "user.json"

# Пайдаланушы деректерін жадыда сақтайтын сөздік: {str(user_id): {"name": ..., "color": ...}}
user_data: dict[str, dict[str, str]] = {}


def load_user_data() -> dict[str, dict[str, str]]:
    """Бот іске қосылғанда user.json файлынан деректерді жүктейді."""
    if not os.path.exists(DATA_FILE):
        return {}
    try:
        with open(DATA_FILE, "r", encoding="utf-8") as file:
            data = json.load(file)
            # Барлық кілттерді жол (str) түрінде сақтау үшін қалыпқа келтіреміз
            return {str(k): v for k, v in data.items()}
    except (json.JSONDecodeError, OSError) as err:
        print(f"JSON файлын оқу қатесі: {err}")
        return {}


def save_user_data() -> None:
    """user_data сөздігін user.json файлына жазады."""
    try:
        with open(DATA_FILE, "w", encoding="utf-8") as file:
            json.dump(user_data, file, ensure_ascii=False, indent=2)
    except OSError as err:
        print(f"JSON файлына жазу қатесі: {err}")


class ProfileForm(StatesGroup):
    """Ат пен сүйікті түсті сұрауға арналған күйлер."""
    waiting_for_name = State()
    waiting_for_color = State()


dp = Dispatcher()


@dp.message(Command("start"))
async def cmd_start(message: Message, state: FSMContext) -> None:
    """/start командасы: профиль толтыруды бастайды."""
    await state.set_state(ProfileForm.waiting_for_name)
    await message.answer("Сәлем! Профильді толтырайық. Атың кім?")


@dp.message(ProfileForm.waiting_for_name, F.text)
async def process_name(message: Message, state: FSMContext) -> None:
    """Пайдаланушының атын қабылдап, сүйікті түсін сұрайды."""
    name = message.text.strip()
    if not name:
        await message.answer("Атың бос болмауы керек. Қайта жазып көрші:")
        return

    # Атын уақытша FSM жадында сақтаймыз
    await state.update_data(name=name)
    await state.set_state(ProfileForm.waiting_for_color)
    await message.answer("Жақсы! Енді сүйікті түсің қандай?")


@dp.message(ProfileForm.waiting_for_color, F.text)
async def process_color(message: Message, state: FSMContext) -> None:
    """Ат пен түсті user_data сөздігіне және user.json файлына сақтайды."""
    color = message.text.strip()
    if not color:
        await message.answer("Түсті жазуды ұмытпа. Қайта енгіз:")
        return

    fsm_data = await state.get_data()
    name = fsm_data.get("name", "")
    user_id = str(message.from_user.id)

    # Деректерді user_data сөздігіне user_id кілті бойынша жазамыз
    user_data[user_id] = {
        "name": name,
        "color": color,
    }

    # Өзгерістерді бірден user.json файлына сақтаймыз
    save_user_data()

    await state.clear()
    await message.answer(
        f"Сақталды!\n"
        f"Атың: {name}\n"
        f"Түсің: {color}\n\n"
        f"Деректерді көру үшін /profile командасын жаз."
    )


@dp.message(Command("profile"))
async def cmd_profile(message: Message) -> None:
    """/profile командасы: сақталған профильді көрсетеді."""
    user_id = str(message.from_user.id)
    profile = user_data.get(user_id)

    if not profile:
        await message.answer(
            "Сенің профилің әлі сақталмаған.\n"
            "Толтыру үшін /start командасын бас."
        )
        return

    await message.answer(
        f"👤 **Сенің профилің**\n"
        f"• ID: `{user_id}`\n"
        f"• Аты: {profile.get('name', '—')}\n"
        f"• Сүйікті түсі: {profile.get('color', '—')}",
        parse_mode="Markdown",
    )


async def main() -> None:
    """Ботты іске қосу нүктесі."""
    global user_data
    # Іске қосылғанда файлдан деректерді жүктейміз
    user_data = load_user_data()

    bot = Bot(token=TOKEN)
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
