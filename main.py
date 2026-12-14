import asyncio
import html
import logging
import os
import random
import sqlite3
import time
from typing import Any, Optional

from aiogram import Bot, Dispatcher, F, Router
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.filters import Command
from aiogram.types import Message

# =======================
# КОНФИГУРАЦИЯ
# =======================

BOT_TOKEN = os.getenv("BOT_TOKEN", "9102507894:AAGh03wXgx6XHBwvUDIEcyNNegjZGLQgywM")
DB_PATH = os.getenv("MLB_DB_PATH", "mlbb.bot.db")
PORT = int(os.getenv("PORT", "8080"))

logging.basicConfig(level=logging.INFO)
router = Router()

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
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())