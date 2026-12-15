import asyncio
import os
import aiohttp
from aiohttp import web
from typing import Any, Optional

from aiogram import Bot, Dispatcher, F, Router
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.filters import Command
from aiogram.types import Message

# =======================
# КОНФИГУРАЦИЯ
# =======================

BOT_TOKEN = os.getenv("BOT_TOKEN", "9102507894:AAFdqk_-cC4EA_LnRSzhd5TGUE1h4Zxjj6k")
DB_PATH = os.getenv("MLB_DB_PATH", "mlbb.bot.db")
PORT = int(os.getenv("PORT", "8080"))
def init_db():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS profiles (
            user_id INTEGER PRIMARY KEY,
            nickname TEXT,
            hero TEXT,
            rank TEXT
        )
    ''')
    conn.commit()
    conn.close()
logging.basicConfig(level=logging.INFO)
router = Router()
async def handle(request):
    return web.Response(text="Bot is running")
async def start_web_server():
app = web.Application()
app.router.add_get("/", handle)
runner = web.AppRunner(app)
await runner.setup()
site = web.TCSite(runner, "0.0.0.0", 8080)
await site.start()

# =======================
# БАЗА ГЕРОЕВ MLBB
# =======================

HEROES_CATEGORIES = {
    "tank": ("Танки", []),
    "fighter": ("Бойцы", []),
    "assassin": ("Убийцы", []),
    "mage": ("Маги", []),
    "marksman": ("Стрелки", []),
    "support": ("Поддержка", [])
}

# =======================
# ХЕНДЛЕРЫ
# =======================
@router.message(Command("create"))
async def cmd_create(message: Message):
    user_id = message.from_user.id
    nickname = message.from_user.first_name
    hero = ""
    rank = ""

    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute('''
        INSERT OR REPLACE INTO profiles (user_id, nickname, hero, rank)
        VALUES (?, ?, ?, ?)
    ''', (user_id, nickname, hero, rank))
    conn.commit()
    conn.close()

    await message.answer("Профіль створено!")

@router.message(Command("start"))
async def cmd_start(message: Message):
    await message.answer("Привет! Я бот-помощник по MLBB. Используй меню или команды для работы.")

# =======================
# ЗАПУСК БОТА
# =======================

async def main():
    bot = Bot(token=BOT_TOKEN, default=DefaultBotProperties(parse_mode=ParseMode.HTML))
    dp = Dispatcher()
    dp.include_router(router)
    
    await bot.delete_webhook(drop_pending_updates=True)
    await start\_web\_server()
    await dp.start_polling(bot)

if __name__ == "__main__":

    init_db()

    asyncio.run(main())