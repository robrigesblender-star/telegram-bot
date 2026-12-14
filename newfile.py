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
from aiogram.filters import Command, CommandObject
from aiogram.types import (
    CallbackQuery,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    Message,
)

# ==============================================================================
# КОНФИГУРАЦИЯ
# ==============================================================================
BOT_TOKEN = os.getenv("BOT_TOKEN", "9102507894:AAGh03wXgx6XHBwvUDIEcyNNegjZGLQgywM")
DB_PATH = os.getenv("MLBB_DB_PATH", "mlbb_bot.db")

logging.basicConfig(level=logging.INFO)
router = Router()

# ==============================================================================
# БАЗА ГЕРОЕВ, СБОРОК И КОНТРПИКОВ MLBB
# ==============================================================================
HEROES: dict[str, dict[str, Any]] = {
    "tigreal": {
        "name": "Тигрил (Tigreal)",
        "aliases": ["тигрил", "tigreal", "тигр"],
        "role": "Танк / Роум",
        "spell": "Вспышка (Flicker)",
        "emblem": "Эмблема Танка: Стойкость + Упорство + Сотрясающий удар",
        "build": [
            "Сапоги стойкости (Покровительство)",
            "Господство льда",
            "Щит Афины",
            "Древняя кираса",
            "Бессмертие",
            "Сияющая броня",
        ],
        "counters": ["Дигги (Diggie)", "Валир (Valir)", "Акай (Akai)", "Минотавр"],
        "strong_against": ["Лейла", "Мия", "Одетта", "Фарса"],
        "tip": "Используй комбо: Вспышка + Ультимейт, затем 2-й навык для толкания врагов под башню.",
    },
    "franco": {
        "name": "Франко (Franco)",
        "aliases": ["франко", "franco"],
        "role": "Танк / Роум",
        "spell": "Вспышка (Flicker)",
        "emblem": "Эмблема Поддержки: Проворство + Тяга к победе + Фокусировка",
        "build": [
            "Скороходы (Скрытность)",
            "Господство льда",
            "Щит Афины",
            "Древняя кираса",
            "Оракул",
            "Бессмертие",
        ],
        "counters": ["Чу (Chou)", "Тигрил", "Мия", "Ванван"],
        "strong_against": ["Фанни", "Линг", "Хаябуса", "Ланселот"],
        "tip": "Береги ультимейт (подавление) на самых мобильных убийц врага — Фанни или Линга.",
    },
    "angela": {
        "name": "Ангела (Angela)",
        "aliases": ["ангела", "angela", "анжела"],
        "role": "Поддержка / Роум",
        "spell": "Вспышка / Очищение",
        "emblem": "Эмблема Поддержки: Проворство + Тяга к победе + Фокусировка",
        "build": [
            "Магические ботинки (Благословение)",
            "Фляга оазиса",
            "Мимолетное время",
            "Ожерелье заточения",
            "Ледяной жезл",
            "Бессмертие",
        ],
        "counters": ["Сабер", "Кагура", "Эйдора", "Инь"],
        "strong_against": ["Алукард", "Линг", "Джулиан", "Мартис"],
        "tip": "Следи за мини-картой: ультимейт в лесника или бойца на 4 уровне переворачивает любой ганг.",
    },
    "chou": {
        "name": "Чу (Chou)",
        "aliases": ["чу", "chou"],
        "role": "Боец / Роум или Эксп",
        "spell": "Вспышка (Flicker)",
        "emblem": "Эмблема Убийцы: Разрыв + Мастер оружия + Смертельный удар",
        "build": [
            "Сапоги стойкости",
            "Клинок семи морей",
            "Бесконечная битва",
            "Злобный рык",
            "Клинок отчаяния",
            "Бессмертие",
        ],
        "counters": ["Фовеус", "Минситтар", "Халид", "Эсмеральда"],
        "strong_against": ["Лейла", "Иксия", "Фарса", "Ксавьер"],
        "tip": "Второй навык даёт иммунитет к контролю — лови им вражеские станы.",
    },
    "yu_zhong": {
        "name": "Чонг (Yu Zhong)",
        "aliases": ["чонг", "ю чонг", "yu zhong", "yuzhong"],
        "role": "Боец / Эксп",
        "spell": "Оцепенение (Petrify)",
        "emblem": "Эмблема Бойца: Твёрдость + Фестиваль крови + Храбрый удар",
        "build": [
            "Сапоги стойкости",
            "Топор войны",
            "Удар охотника",
            "Оракул",
            "Древняя кираса",
            "Бессмертие",
        ],
        "counters": ["Баксий", "Дайрот", "Эсмеральда", "Дариус"],
        "strong_against": ["Лейла", "Ксавьер", "Чжусинь", "Эстес"],
        "tip": "Залетай в драку в форме дракона, приземляйся на стрелка или мага и сразу прожимай Оцепенение.",
    },
    "ling": {
        "name": "Линг (Ling)",
        "aliases": ["линг", "ling"],
        "role": "Убийца / Лес",
        "spell": "Возмездие (Retribution)",
        "emblem": "Эмблема Убийцы: Фатальность + Охотник за головами + Смертельный удар",
        "build": [
            "Сапоги стойкости (Ледяное возмездие)",
            "Ярость берсерка",
            "Говорящий с ветром",
            "Бесконечная битва",
            "Злобный рык",
            "Бессмертие",
        ],
        "counters": ["Франко", "Каджа", "Минситтар", "Сабер", "Фовеус"],
        "strong_against": ["Лейла", "Ханаби", "Горд", "Ксавьер"],
        "tip": "Сильно зависит от синего баффа. После ультимейта собирай все 4 меча для сброса 2-го навыка.",
    },
    "fanny": {
        "name": "Фанни (Fanny)",
        "aliases": ["фанни", "fanny", "фани"],
        "role": "Убийца / Лес",
        "spell": "Возмездие (Retribution)",
        "emblem": "Эмблема Убийцы: Разрыв + Охотник за головами + Смертельный удар",
        "build": [
            "Сапоги стойкости (Ледяное возмездие)",
            "Клинок семи морей",
            "Удар охотника",
            "Злобный рык",
            "Клинок отчаяния",
            "Древняя кираса / Бессмертие",
        ],
        "counters": ["Хуфра", "Франко", "Каджа", "Сабер", "Минситтар"],
        "strong_against": ["Мия", "Лейла", "Вексана", "Нана"],
        "tip": "Всегда защищай свой синий бафф на 1-й минуте и не залетай под жёсткий точечный контроль.",
    },
    "kagura": {
        "name": "Кагура (Kagura)",
        "aliases": ["кагура", "kagura"],
        "role": "Маг / Мид",
        "spell": "Вспышка (Flicker) / Огненный выстрел",
        "emblem": "Эмблема Мага: Проницательность + Сделка с оружием + Смертельное воспламенение",
        "build": [
            "Сапоги заклинателя",
            "Жезл молний",
            "Гениальный жезл",
            "Священный кристалл",
            "Божественный меч",
            "Зимний жезл",
        ],
        "counters": ["Ланселот", "Бенедетта", "Лолита", "Халид"],
        "strong_against": ["Иксия", "Лейла", "Горд", "Эйдора"],
        "tip": "Классическое комбо: 1 → 3 (без зонта/с зонтом) → 1 → 2 → 3 для мгновенного взрыва задней линии.",
    },
    "valentina": {
        "name": "Валентина (Valentina)",
        "aliases": ["валентина", "valentina", "валя"],
        "role": "Маг / Мид",
        "spell": "Вспышка (Flicker)",
        "emblem": "Эмблема Мага: Проворство + Сделка с оружием + Нечистая ярость",
        "build": [
            "Магические ботинки",
            "Зачарованный талисман",
            "Палочка снежной королевы",
            "Божественный меч",
            "Священный кристалл",
            "Зимний жезл",
        ],
        "counters": ["Фарса", "Ксавьер", "Ло Йи", "Новария"],
        "strong_against": ["Тигрил", "Атлас", "Ангела", "Эстес", "Ванван"],
        "tip": "Лучше всего заходит против врагов с сильными командными ультимейтами (Тигрил, Фарамис, Ангела).",
    },
    "beatrix": {
        "name": "Беатрикс (Beatrix)",
        "aliases": ["беатрикс", "beatrix", "беа"],
        "role": "Стрелок / Голд",
        "spell": "Вспышка (Flicker)",
        "emblem": "Эмблема Убийцы: Разрыв + Мастер оружия + Поиск слабостей",
        "build": [
            "Сапоги воина",
            "Клинок семи морей",
            "Охотник на демонов / Удар охотника",
            "Злобный рык",
            "Клинок отчаяния",
            "Ветер природы / Бессмертие",
        ],
        "counters": ["Наталия", "Хелкарт", "Сабер", "Кайя"],
        "strong_against": ["Мия", "Лейла", "Ханаби", "Броуди"],
        "tip": "Для быстрой зачистки волн и тимфайтов держи Ракетницу (Bennett) + Пистолеты-пулемёты (Nibiru).",
    },
    "layla": {
        "name": "Лейла (Layla)",
        "aliases": ["лейла", "layla"],
        "role": "Стрелок / Голд",
        "spell": "Вспышка (Flicker) / Очищение",
        "emblem": "Эмблема Стрелка: Фатальность + Мастер оружия + Поиск слабостей",
        "build": [
            "Сапоги спешки",
            "Говорящий с ветром",
            "Ярость берсерка",
            "Когти Хааса",
            "Злобный рык",
            "Ветер природы / Бессмертие",
        ],
        "counters": ["Линг", "Фанни", "Наталия", "Сабер", "Чонг"],
        "strong_against": ["Мия", "Москов", "Кэрри"],
        "tip": "Держи максимальную дистанцию: твой пассивный навык увеличивает урон, чем дальше ты от цели.",
    },
}

# ==============================================================================
# ВОПРОСЫ ДЛЯ ВИКТОРИНЫ
# ==============================================================================
QUIZ_QUESTIONS = [
    {
        "q": "Какой предмет даёт активный иммунитет к физическому урону на 2 секунды (для стрелков)?",
        "options": ["Ветер природы", "Зимний жезл", "Щит Афины", "Бессмертие"],
        "answer": 0,
    },
    {
        "q": "Какой герой может скопировать ультимейт противника?",
        "options": ["Кагура", "Валентина", "Веексана", "Селена"],
        "answer": 1,
    },
    {
        "q": "На какой минуте появляется первый Лорд?",
        "options": ["На 5-й минуте", "На 8-й минуте", "На 10-й минуте", "На 12-й минуте"],
        "answer": 1,
    },
    {
        "q": "Какой герой полностью контрит массовый ультимейт Тигрила или Атласа своим ультимейтом?",
        "options": ["Ангела", "Дигги", "Эстес", "Рафаэль"],
        "answer": 1,
    },
    {
        "q": "Какой предмет лучше всего режет вражеский отхил (вампиризм и щиты) у физиков и танков?",
        "options": ["Клинок отчаяния", "Господство льда", "Древняя кираса", "Оракул"],
        "answer": 1,
    },
    {
        "q": "Сколько золота нужно для первой покупки благословения роумера, чтобы не забирать опыт у союзников?",
        "options": ["0 (покупается бесплатно с ботинком)", "300 золота", "600 золота", "1000 золота"],
        "answer": 0,
    },
    {
        "q": "Чьим учителем в лоре MLBB является Тигрил или кто состоит в отряде Света? Кто является капитаном Имперского рыцарства Монийской Империи?",
        "options": ["Алукард", "Тигрил", "Грейнджер", "Ланселот"],
        "answer": 1,
    },
    {
        "q": "Какое заклинание чаще всего берёт Фанни?",
        "options": ["Вспышка", "Возмездие", "Вдохновение", "Оцепенение"],
        "answer": 1,
    },
]

# ==============================================================================
# СОЦИАЛЬНЫЕ НАСТРОЙКИ (КАК В MLBB)
# ==============================================================================
GIFTS = {
    "rose": {
        "title": "🌹 Розочка",
        "cost": 10,
        "pop": 10,
        "affinity": 5,
        "desc": "Классическая роза как в профиле MLBB",
    },
    "like": {
        "title": "👍 Лайк в профиле",
        "cost": 5,
        "pop": 5,
        "affinity": 2,
        "desc": "Лайк после хорошей катки",
    },
    "heart": {
        "title": "💖 Сердечко напарника",
        "cost": 25,
        "pop": 30,
        "affinity": 15,
        "desc": "Для любимого дуо / роумера",
    },
    "crown": {
        "title": "👑 Корона Легенды",
        "cost": 60,
        "pop": 80,
        "affinity": 40,
        "desc": "Королевский подарок MVP",
    },
}

PRESET_STATUSES = [
    "🔥 Ищу дуо/трио в ранг",
    "⚔️ В катке, не мешать",
    "🏆 Пушу Мифик",
    "🎲 Только классика / по фану",
    "☕ АФК / отдыхаю",
    "🛡️ Мейн роум, готов тащить",
]

ROLES = {
    "roam": "🛡️ Роум",
    "jungle": "🌲 Лес",
    "mid": "🔮 Мид",
    "gold": "🏹 Голд",
    "exp": "⚔️ Эксп",
}

# ==============================================================================
# БАЗА ДАННЫХ (SQLite)
# ==============================================================================
def get_conn() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    with get_conn() as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS users (
                user_id INTEGER PRIMARY KEY,
                username TEXT,
                full_name TEXT,
                mlbb_rank TEXT DEFAULT 'Эпик',
                main_role TEXT DEFAULT 'Универсал',
                status_text TEXT DEFAULT '🎮 В сети',
                status_updated_at INTEGER DEFAULT 0,
                coins INTEGER DEFAULT 50,
                popularity INTEGER DEFAULT 0,
                roses_count INTEGER DEFAULT 0,
                likes_count INTEGER DEFAULT 0,
                hearts_count INTEGER DEFAULT 0,
                crowns_count INTEGER DEFAULT 0,
                quiz_score INTEGER DEFAULT 0,
                partner_id INTEGER DEFAULT NULL,
                last_daily INTEGER DEFAULT 0
            );

            CREATE TABLE IF NOT EXISTS affinity (
                user_a INTEGER,
                user_b INTEGER,
                points INTEGER DEFAULT 0,
                PRIMARY KEY (user_a, user_b)
            );

            CREATE TABLE IF NOT EXISTS parties (
                party_id INTEGER PRIMARY KEY AUTOINCREMENT,
                chat_id INTEGER,
                creator_id INTEGER,
                creator_name TEXT,
                mode_text TEXT,
                roam_id INTEGER,
                roam_name TEXT,
                jungle_id INTEGER,
                jungle_name TEXT,
                mid_id INTEGER,
                mid_name TEXT,
                gold_id INTEGER,
                gold_name TEXT,
                exp_id INTEGER,
                exp_name TEXT,
                is_closed INTEGER DEFAULT 0
            );
            """
        )


def ensure_user(user_id: int, username: Optional[str], full_name: str) -> sqlite3.Row:
    with get_conn() as conn:
        row = conn.execute("SELECT * FROM users WHERE user_id = ?", (user_id,)).fetchone()
        if row is None:
            conn.execute(
                "INSERT INTO users (user_id, username, full_name, status_updated_at) VALUES (?, ?, ?, ?)",
                (user_id, username, full_name, int(time.time())),
            )
        else:
            conn.execute(
                "UPDATE users SET username = ?, full_name = ? WHERE user_id = ?",
                (username, full_name, user_id),
            )
        return conn.execute("SELECT * FROM users WHERE user_id = ?", (user_id,)).fetchone()


def add_affinity(u1: int, u2: int, pts: int) -> int:
    a, b = min(u1, u2), max(u1, u2)
    with get_conn() as conn:
        conn.execute(
            """
            INSERT INTO affinity (user_a, user_b, points) VALUES (?, ?, ?)
            ON CONFLICT(user_a, user_b) DO UPDATE SET points = points + excluded.points
            """,
            (a, b, pts),
        )
        row = conn.execute(
            "SELECT points FROM affinity WHERE user_a = ? AND user_b = ?", (a, b)
        ).fetchone()
        return row["points"]


def get_affinity_level(points: int) -> str:
    if points >= 200:
        return "💞 Родственная душа"
    if points >= 100:
        return "🔥 Лучший напарник"
    if points >= 40:
        return "🤝 Бро по каткам"
    if points >= 10:
        return "✨ Знакомые"
    return "🌱 Новое знакомство"


def get_top_affinity_for_user(user_id: int) -> list[tuple[str, int]]:
    with get_conn() as conn:
        rows = conn.execute(
            """
            SELECT
                CASE WHEN user_a = ? THEN user_b ELSE user_a END AS other_id,
                points
            FROM affinity
            WHERE user_a = ? OR user_b = ?
            ORDER BY points DESC
            LIMIT 3
            """,
            (user_id, user_id, user_id),
        ).fetchall()
        result = []
        for r in rows:
            other = conn.execute(
                "SELECT full_name FROM users WHERE user_id = ?", (r["other_id"],)
            ).fetchone()
            name = other["full_name"] if other else f"ID {r['other_id']}"
            result.append((name, r["points"]))
        return result


# ==============================================================================
# ПОМОЩНИКИ ДЛЯ ГЕРОЕВ И ПРОФИЛЯ
# ==============================================================================
def find_hero(query: str) -> Optional[dict[str, Any]]:
    q = query.strip().lower()
    if not q:
        return None
    for key, data in HEROES.items():
        if q == key or q in data["aliases"]:
            return data
    for key, data in HEROES.items():
        if q in key or any(q in a for a in data["aliases"]):
            return data
    return None


def format_profile(user: sqlite3.Row) -> str:
    name = html.escape(user["full_name"] or "Игрок")
    rank = html.escape(user["mlbb_rank"])
    role = html.escape(user["main_role"])
    status = html.escape(user["status_text"])

    partner_line = "Нет"
    if user["partner_id"]:
        with get_conn() as conn:
            p = conn.execute(
                "SELECT full_name FROM users WHERE user_id = ?", (user["partner_id"],)
            ).fetchone()
            if p:
                partner_line = f"💍 {html.escape(p['full_name'])}"

    top_aff = get_top_affinity_for_user(user["user_id"])
    aff_text = (
        "\n".join(
            f"  • {html.escape(n)}: <b>{pts}</b> ({get_affinity_level(pts)})"
            for n, pts in top_aff
        )
        if top_aff
        else "  • Пока нет близости — подарите 🌹!"
    )

    return (
        f"🪪 <b>Профиль MLBB: {name}</b>\n"
        f"💬 <b>Статус в чате:</b> <i>{status}</i>\n"
        f"🏅 <b>Ранг:</b> {rank} | <b>Мейн:</b> {role}\n"
        f"💑 <b>Пара / Близкий:</b> {partner_line}\n\n"
        f"✨ <b>Социальное:</b>\n"
        f"  • ❤️ Популярность: <b>{user['popularity']}</b>\n"
        f"  • 🌹 Розочек: {user['roses_count']} | 👍 Лайков: {user['likes_count']}\n"
        f"  • 💖 Сердец: {user['hearts_count']} | 👑 Корон: {user['crowns_count']}\n"
        f"  • 🪙 Монеты подарков: <b>{user['coins']}</b>\n"
        f"  • 🧠 Очки викторины: <b>{user['quiz_score']}</b>\n\n"
        f"🤝 <b>Топ близости:</b>\n{aff_text}"
    )


def main_menu_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text="⚔️ Сборки и контрпики", callback_data="menu:heroes"),
                InlineKeyboardButton(text="🧠 Викторина", callback_data="menu:quiz"),
            ],
            [
                InlineKeyboardButton(text="🎮 Собрать пати", callback_data="menu:party"),
                InlineKeyboardButton(text="💬 Мой статус", callback_data="menu:status"),
            ],
            [
                InlineKeyboardButton(text="🪪 Мой профиль", callback_data="menu:profile"),
                InlineKeyboardButton(text="🎁 Ежедневный бонус", callback_data="menu:daily"),
            ],
        ]
    )


# ==============================================================================
# БАЗОВЫЕ КОМАНДЫ И МЕНЮ
# ==============================================================================
@router.message(Command("start", "help"))
async def cmd_start(message: Message) -> None:
    if not message.from_user:
        return
    ensure_user(message.from_user.id, message.from_user.username, message.from_user.full_name)
    text = (
        "⚔️ <b>MLBB Помощник и Социальный бот для чата!</b>\n\n"
        "<b>Герои и мета:</b>\n"
        "• <code>/build Тигрил</code> — сборка, эмблемы, заклинание и советы\n"
        "• <code>/counter Фанни</code> — кем контрить героя\n"
        "• <code>/heroes</code> — список всех героев в базе\n\n"
        "<b>Игры и пати:</b>\n"
        "• <code>/quiz</code> — викторина по MLBB\n"
        "• <code>/party Ранг Мифик</code> — собрать пати по ролям в чате\n\n"
        "<b>Социальное (как в MLBB) и статус в чате:</b>\n"
        "• <code>/status Ищу дуо в ранг</code> — поставить статус в чате\n"
        "• <code>/chat_status</code> — статусы всех игроков чата\n"
        "• <code>/profile</code> — твой профиль (или ответом на чужое сообщение)\n"
        "• <code>/rose</code> или напиши <code>+розочка</code> в ответ на сообщение — подарить 🌹!\n"
        "• <code>/gift</code> (в ответ на сообщение) — меню подарков (🌹, 👍, 💖, 👑)\n"
        "• <code>/partner</code> (в ответ на сообщение) — предложить пару в профиле\n"
        "• <code>/setrank Мифик</code> | <code>/setrole Роум</code> — настроить карточку\n"
        "• <code>/daily</code> — забрать ежедневные монеты на подарки\n"
        "• <code>/top_pop</code> | <code>/top_quiz</code> — рейтинги чата"
    )
    await message.answer(text, reply_markup=main_menu_kb())


# ==============================================================================
# 1. ГЕРОИ, СБОРКИ И КОНТРПИКИ
# ==============================================================================
@router.message(Command("heroes"))
async def cmd_heroes(message: Message) -> None:
    buttons = []
    row = []
    for key, data in HEROES.items():
        row.append(InlineKeyboardButton(text=data["name"], callback_data=f"hero:{key}"))
        if len(row) == 2:
            buttons.append(row)
            row = []
    if row:
        buttons.append(row)
    await message.answer(
        "⚔️ <b>Выбери героя для просмотра сборки и контрпиков:</b>",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=buttons),
    )


def format_hero_card(hero: dict[str, Any]) -> str:
    items = "\n".join(f"  {i}. {item}" for i, item in enumerate(hero["build"], 1))
    counters = ", ".join(hero["counters"])
    strong = ", ".join(hero["strong_against"])
    return (
        f"⚔️ <b>{hero['name']}</b>\n"
        f"🎭 <b>Роль:</b> {hero['role']}\n"
        f"✨ <b>Заклинание:</b> {hero['spell']}\n"
        f"🛡 <b>Эмблемы:</b> {hero['emblem']}\n\n"
        f"🎒 <b>Сборка:</b>\n{items}\n\n"
        f"🚫 <b>Контрпики (опасайся):</b> {counters}\n"
        f"💪 <b>Силён против:</b> {strong}\n"
        f"💡 <b>Совет:</b> {hero['tip']}"
    )


@router.message(Command("build", "counter"))
async def cmd_build(message: Message, command: CommandObject) -> None:
    if not command.args:
        await message.answer("Напиши имя героя, например: <code>/build Тигрил</code> или <code>/counter Фанни</code>")
        return
    hero = find_hero(command.args)
    if not hero:
        await message.answer("Герой не найден в базе. Посмотри доступных через <code>/heroes</code>.")
        return
    await message.answer(format_hero_card(hero))


@router.callback_query(F.data.startswith("hero:"))
async def cb_hero(callback: CallbackQuery) -> None:
    key = callback.data.split(":", 1)[1]
    hero = HEROES.get(key)
    if hero and callback.message:
        await callback.message.edit_text(format_hero_card(hero))
    await callback.answer()


# ==============================================================================
# 2. ВИКТОРИНА ПО MLBB
# ==============================================================================
async def send_quiz(target: Message) -> None:
    q_idx = random.randrange(len(QUIZ_QUESTIONS))
    q = QUIZ_QUESTIONS[q_idx]
    buttons = [
        [InlineKeyboardButton(text=opt, callback_data=f"quiz:{q_idx}:{i}")]
        for i, opt in enumerate(q["options"])
    ]
    await target.answer(
        f"🧠 <b>Викторина MLBB:</b>\n\n{q['q']}",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=buttons),
    )


@router.message(Command("quiz"))
async def cmd_quiz(message: Message) -> None:
    if message.from_user:
        ensure_user(message.from_user.id, message.from_user.username, message.from_user.full_name)
    await send_quiz(message)


@router.callback_query(F.data.startswith("quiz:"))
async def cb_quiz(callback: CallbackQuery) -> None:
    if not callback.from_user or not callback.message:
        return
    _, q_idx_s, opt_idx_s = callback.data.split(":")
    q_idx, opt_idx = int(q_idx_s), int(opt_idx_s)
    q = QUIZ_QUESTIONS[q_idx]
    user = ensure_user(
        callback.from_user.id, callback.from_user.username, callback.from_user.full_name
    )
    name = html.escape(user["full_name"])

    if opt_idx == q["answer"]:
        with get_conn() as conn:
            conn.execute(
                "UPDATE users SET quiz_score = quiz_score + 10, coins = coins + 5 WHERE user_id = ?",
                (callback.from_user.id,),
            )
        await callback.message.edit_text(
            f"🧠 <b>{q['q']}</b>\n\n"
            f"✅ <b>{name}</b> ответил(а) верно: <b>{q['options'][opt_idx]}</b>!\n"
            f"+10 очков викторины и +5 🪙 на подарки."
        )
    else:
        right = q["options"][q["answer"]]
        await callback.message.edit_text(
            f"🧠 <b>{q['q']}</b>\n\n"
            f"❌ <b>{name}</b> выбрал(а) неверно.\n"
            f"Правильный ответ: <b>{right}</b>."
        )
    await callback.answer()


# ==============================================================================
# 3. СБОР ПАТИ / ЛОББИ ПО РОЛЯМ
# ==============================================================================
def render_party(party: sqlite3.Row) -> tuple[str, InlineKeyboardMarkup]:
    lines = [
        f"🎮 <b>Сбор пати в MLBB</b> ({html.escape(party['mode_text'])})",
        f"👑 Создал: {html.escape(party['creator_name'])}\n",
    ]
    filled = 0
    for r_key, r_label in ROLES.items():
        p_name = party[f"{r_key}_name"]
        if p_name:
            filled += 1
            lines.append(f"{r_label}: <b>{html.escape(p_name)}</b>")
        else:
            lines.append(f"{r_label}: <i>свободно</i>")

    if party["is_closed"]:
        lines.append("\n🔒 <b>Лобби закрыто / игра началась!</b>")
        return "\n".join(lines), InlineKeyboardMarkup(inline_keyboard=[])

    if filled == 5:
        lines.append("\n🔥 <b>Фулл-пати собрано (5/5)! Гоу в катку!</b>")

    kb = InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text="🛡️ Роум", callback_data=f"party_join:{party['party_id']}:roam"),
                InlineKeyboardButton(text="🌲 Лес", callback_data=f"party_join:{party['party_id']}:jungle"),
                InlineKeyboardButton(text="🔮 Мид", callback_data=f"party_join:{party['party_id']}:mid"),
            ],
            [
                InlineKeyboardButton(text="🏹 Голд", callback_data=f"party_join:{party['party_id']}:gold"),
                InlineKeyboardButton(text="⚔️ Эксп", callback_data=f"party_join:{party['party_id']}:exp"),
            ],
            [
                InlineKeyboardButton(text="🚪 Выйти", callback_data=f"party_leave:{party['party_id']}"),
                InlineKeyboardButton(text="🔒 Закрыть лобби", callback_data=f"party_close:{party['party_id']}"),
            ],
        ]
    )
    return "\n".join(lines), kb


async def create_party_message(target: Message, user_id: int, full_name: str, mode_text: str) -> None:
    with get_conn() as conn:
        cur = conn.execute(
            "INSERT INTO parties (chat_id, creator_id, creator_name, mode_text) VALUES (?, ?, ?, ?)",
            (target.chat.id, user_id, full_name, mode_text),
        )
        party_id = cur.lastrowid
        party = conn.execute("SELECT * FROM parties WHERE party_id = ?", (party_id,)).fetchone()
    text, kb = render_party(party)
    await target.answer(text, reply_markup=kb)


@router.message(Command("party"))
async def cmd_party(message: Message, command: CommandObject) -> None:
    if not message.from_user:
        return
    ensure_user(message.from_user.id, message.from_user.username, message.from_user.full_name)
    mode = command.args.strip() if command.args else "Ранг / Классика"
    await create_party_message(message, message.from_user.id, message.from_user.full_name, mode)


@router.callback_query(F.data.startswith("party_join:"))
async def cb_party_join(callback: CallbackQuery) -> None:
    if not callback.from_user or not callback.message:
        return
    _, pid_s, role = callback.data.split(":")
    pid = int(pid_s)
    uid = callback.from_user.id
    uname = callback.from_user.full_name

    with get_conn() as conn:
        party = conn.execute("SELECT * FROM parties WHERE party_id = ?", (pid,)).fetchone()
        if not party or party["is_closed"]:
            await callback.answer("Лобби уже закрыто.", show_alert=True)
            return
        if party[f"{role}_id"] and party[f"{role}_id"] != uid:
            await callback.answer("Эта роль уже занята!", show_alert=True)
            return
        # Освобождаем прошлую роль этого игрока в данном лобби
        for r_key in ROLES:
            if party[f"{r_key}_id"] == uid:
                conn.execute(
                    f"UPDATE parties SET {r_key}_id = NULL, {r_key}_name = NULL WHERE party_id = ?",
                    (pid,),
                )
        conn.execute(
            f"UPDATE parties SET {role}_id = ?, {role}_name = ? WHERE party_id = ?",
            (uid, uname, pid),
        )
        party = conn.execute("SELECT * FROM parties WHERE party_id = ?", (pid,)).fetchone()

    text, kb = render_party(party)
    await callback.message.edit_text(text, reply_markup=kb)
    await callback.answer(f"Ты занял(а) роль: {ROLES[role]}")


@router.callback_query(F.data.startswith("party_leave:"))
async def cb_party_leave(callback: CallbackQuery) -> None:
    if not callback.from_user or not callback.message:
        return
    pid = int(callback.data.split(":")[1])
    uid = callback.from_user.id
    with get_conn() as conn:
        party = conn.execute("SELECT * FROM parties WHERE party_id = ?", (pid,)).fetchone()
        if not party or party["is_closed"]:
            await callback.answer("Лобби закрыто.", show_alert=True)
            return
        for r_key in ROLES:
            if party[f"{r_key}_id"] == uid:
                conn.execute(
                    f"UPDATE parties SET {r_key}_id = NULL, {r_key}_name = NULL WHERE party_id = ?",
                    (pid,),
                )
        party = conn.execute("SELECT * FROM parties WHERE party_id = ?", (pid,)).fetchone()
    text, kb = render_party(party)
    await callback.message.edit_text(text, reply_markup=kb)
    await callback.answer("Ты вышел(ла) из пати.")


@router.callback_query(F.data.startswith("party_close:"))
async def cb_party_close(callback: CallbackQuery) -> None:
    if not callback.from_user or not callback.message:
        return
    pid = int(callback.data.split(":")[1])
    with get_conn() as conn:
        party = conn.execute("SELECT * FROM parties WHERE party_id = ?", (pid,)).fetchone()
        if not party:
            return
        if party["creator_id"] != callback.from_user.id:
            await callback.answer("Закрыть лобби может только создатель!", show_alert=True)
            return
        conn.execute("UPDATE parties SET is_closed = 1 WHERE party_id = ?", (pid,))
        party = conn.execute("SELECT * FROM parties WHERE party_id = ?", (pid,)).fetchone()
    text, kb = render_party(party)
    await callback.message.edit_text(text, reply_markup=kb)
    await callback.answer("Лобби закрыто.")


# ==============================================================================
# 4. СОЦИАЛЬНОЕ КАК В MLBB (РОЗОЧКИ, БЛИЗОСТЬ, ПАРЫ И СТАТУСЫ В ЧАТЕ)
# ==============================================================================
@router.message(Command("status"))
async def cmd_status(message: Message, command: CommandObject) -> None:
    if not message.from_user:
        return
    ensure_user(message.from_user.id, message.from_user.username, message.from_user.full_name)
    if command.args:
        new_status = command.args.strip()[:64]
        with get_conn() as conn:
            conn.execute(
                "UPDATE users SET status_text = ?, status_updated_at = ? WHERE user_id = ?",
                (new_status, int(time.time()), message.from_user.id),
            )
        await message.answer(
            f"💬 Статус для <b>{html.escape(message.from_user.full_name)}</b> обновлён:\n"
            f"<i>{html.escape(new_status)}</i>"
        )
        return

    buttons = [
        [InlineKeyboardButton(text=s, callback_data=f"setstatus:{i}")]
        for i, s in enumerate(PRESET_STATUSES)
    ]
    await message.answer(
        "💬 <b>Выбери статус в чате</b> или задай свой командой <code>/status свой текст</code>:",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=buttons),
    )


@router.callback_query(F.data.startswith("setstatus:"))
async def cb_set_status(callback: CallbackQuery) -> None:
    if not callback.from_user or not callback.message:
        return
    idx = int(callback.data.split(":")[1])
    new_status = PRESET_STATUSES[idx]
    ensure_user(callback.from_user.id, callback.from_user.username, callback.from_user.full_name)
    with get_conn() as conn:
        conn.execute(
            "UPDATE users SET status_text = ?, status_updated_at = ? WHERE user_id = ?",
            (new_status, int(time.time()), callback.from_user.id),
        )
    await callback.message.edit_text(
        f"💬 Статус игрока <b>{html.escape(callback.from_user.full_name)}</b>: <i>{html.escape(new_status)}</i>"
    )
    await callback.answer("Статус обновлён!")


@router.message(Command("chat_status", "online"))
async def cmd_chat_status(message: Message) -> None:
    with get_conn() as conn:
        rows = conn.execute(
            "SELECT full_name, mlbb_rank, main_role, status_text FROM users ORDER BY status_updated_at DESC LIMIT 15"
        ).fetchall()
    if not rows:
        await message.answer("Пока никто не заходил. Напиши /status, чтобы отметить свой статус!")
        return
    lines = ["🟢 <b>Социальное — статусы игроков в чате:</b>\n"]
    for r in rows:
        lines.append(
            f"• <b>{html.escape(r['full_name'])}</b> [{html.escape(r['mlbb_rank'])} · {html.escape(r['main_role'])}]\n"
            f"  └ <i>{html.escape(r['status_text'])}</i>"
        )
    await message.answer("\n".join(lines))


@router.message(Command("setrank"))
async def cmd_setrank(message: Message, command: CommandObject) -> None:
    if not message.from_user:
        return
    if not command.args:
        await message.answer("Укажи ранг, например: <code>/setrank Мифическая слава</code>")
        return
    ensure_user(message.from_user.id, message.from_user.username, message.from_user.full_name)
    rank = command.args.strip()[:30]
    with get_conn() as conn:
        conn.execute("UPDATE users SET mlbb_rank = ? WHERE user_id = ?", (rank, message.from_user.id))
    await message.answer(f"🏅 Ранг обновлён на: <b>{html.escape(rank)}</b>")


@router.message(Command("setrole"))
async def cmd_setrole(message: Message, command: CommandObject) -> None:
    if not message.from_user:
        return
    if not command.args:
        await message.answer("Укажи любимую роль, например: <code>/setrole Роум</code>")
        return
    ensure_user(message.from_user.id, message.from_user.username, message.from_user.full_name)
    role = command.args.strip()[:25]
    with get_conn() as conn:
        conn.execute("UPDATE users SET main_role = ? WHERE user_id = ?", (role, message.from_user.id))
    await message.answer(f"🎭 Основная роль обновлена на: <b>{html.escape(role)}</b>")


@router.message(Command("profile"))
async def cmd_profile(message: Message) -> None:
    if not message.from_user:
        return
    target = message.reply_to_message.from_user if message.reply_to_message else message.from_user
    if not target or target.is_bot:
        await message.answer("Нельзя открыть профиль бота.")
        return
    user = ensure_user(target.id, target.username, target.full_name)
    await message.answer(format_profile(user))


@router.message(Command("daily"))
async def cmd_daily(message: Message) -> None:
    if not message.from_user:
        return
    user = ensure_user(message.from_user.id, message.from_user.username, message.from_user.full_name)
    now = int(time.time())
    if now - user["last_daily"] < 20 * 3600:
        left_h = max(1, (20 * 3600 - (now - user["last_daily"])) // 3600)
        await message.answer(f"⏳ Бонус уже получен! Следующий через ~{left_h} ч.")
        return
    with get_conn() as conn:
        conn.execute(
            "UPDATE users SET coins = coins + 30, last_daily = ? WHERE user_id = ?",
            (now, message.from_user.id),
        )
    await message.answer("🎁 <b>Ежедневный сундук MLBB:</b> +30 🪙 на розочки и подарки!")


async def process_gift(
    sender_id: int,
    sender_name: str,
    target_id: int,
    target_name: str,
    gift_key: str,
) -> str:
    if sender_id == target_id:
        return "😅 Нельзя подарить подарок самому себе!"
    gift = GIFTS[gift_key]
    with get_conn() as conn:
        sender = conn.execute("SELECT coins FROM users WHERE user_id = ?", (sender_id,)).fetchone()
        if not sender or sender["coins"] < gift["cost"]:
            have = sender["coins"] if sender else 0
            return f"🪙 Недостаточно монет (нужно {gift['cost']}, у тебя {have}). Забери <code>/daily</code> или ответь в <code>/quiz</code>!"

        col_map = {
            "rose": "roses_count",
            "like": "likes_count",
            "heart": "hearts_count",
            "crown": "crowns_count",
        }
        col = col_map[gift_key]
        conn.execute("UPDATE users SET coins = coins - ? WHERE user_id = ?", (gift["cost"], sender_id))
        conn.execute(
            f"UPDATE users SET popularity = popularity + ?, {col} = {col} + 1 WHERE user_id = ?",
            (gift["pop"], target_id),
        )
    new_aff = add_affinity(sender_id, target_id, gift["affinity"])
    return (
        f"{gift['title']} <b>{html.escape(sender_name)}</b> → <b>{html.escape(target_name)}</b>!\n"
        f"✨ +{gift['pop']} популярности | 🤝 Близость: <b>{new_aff}</b> ({get_affinity_level(new_aff)})"
    )


@router.message(Command("rose"))
async def cmd_rose(message: Message) -> None:
    if not message.from_user or not message.reply_to_message or not message.reply_to_message.from_user:
        await message.answer("Ответь (Reply) этой командой на сообщение игрока, которому хочешь поставить 🌹 розочку!")
        return
    target = message.reply_to_message.from_user
    if target.is_bot:
        await message.answer("Ботам розочки не нужны, но приятно 😊")
        return
    ensure_user(message.from_user.id, message.from_user.username, message.from_user.full_name)
    ensure_user(target.id, target.username, target.full_name)
    res = await process_gift(
        message.from_user.id, message.from_user.full_name, target.id, target.full_name, "rose"
    )
    await message.answer(res)


@router.message(Command("gift"))
async def cmd_gift(message: Message) -> None:
    if not message.from_user or not message.reply_to_message or not message.reply_to_message.from_user:
        await message.answer("Ответь (Reply) командой <code>/gift</code> на сообщение игрока!")
        return
    target = message.reply_to_message.from_user
    if target.is_bot:
        await message.answer("Нельзя дарить подарки ботам.")
        return
    ensure_user(message.from_user.id, message.from_user.username, message.from_user.full_name)
    ensure_user(target.id, target.username, target.full_name)

    buttons = [
        [
            InlineKeyboardButton(
                text=f"{g['title']} ({g['cost']} 🪙)",
                callback_data=f"gift:{message.from_user.id}:{target.id}:{k}",
            )
        ]
        for k, g in GIFTS.items()
    ]
    await message.answer(
        f"🎁 <b>Выбери подарок для {html.escape(target.full_name)}:</b>",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=buttons),
    )


@router.callback_query(F.data.startswith("gift:"))
async def cb_gift(callback: CallbackQuery) -> None:
    if not callback.from_user or not callback.message:
        return
    _, sender_s, target_s, gift_key = callback.data.split(":")
    sender_id, target_id = int(sender_s), int(target_s)
    if callback.from_user.id != sender_id:
        await callback.answer("Это меню подарков вызвал другой игрок!", show_alert=True)
        return
    with get_conn() as conn:
        t_row = conn.execute("SELECT full_name FROM users WHERE user_id = ?", (target_id,)).fetchone()
    target_name = t_row["full_name"] if t_row else "Игрок"
    res = await process_gift(
        sender_id, callback.from_user.full_name, target_id, target_name, gift_key
    )
    await callback.message.edit_text(res)
    await callback.answer()


@router.message(Command("partner"))
async def cmd_partner(message: Message) -> None:
    if not message.from_user or not message.reply_to_message or not message.reply_to_message.from_user:
        await message.answer("Ответь (Reply) на сообщение игрока, которому хочешь предложить стать парой / дуо!")
        return
    target = message.reply_to_message.from_user
    if target.is_bot or target.id == message.from_user.id:
        await message.answer("Выбери другого реального игрока в чате.")
        return
    ensure_user(message.from_user.id, message.from_user.username, message.from_user.full_name)
    ensure_user(target.id, target.username, target.full_name)

    kb = InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="💍 Принять пару",
                    callback_data=f"partner_acc:{message.from_user.id}:{target.id}",
                ),
                InlineKeyboardButton(
                    text="❌ Отклонить",
                    callback_data=f"partner_dec:{message.from_user.id}:{target.id}",
                ),
            ]
        ]
    )
    await message.answer(
        f"💞 <b>{html.escape(message.from_user.full_name)}</b> предлагает <b>{html.escape(target.full_name)}</b> "
        f"установить статус пары в профиле MLBB!",
        reply_markup=kb,
    )


@router.callback_query(F.data.startswith("partner_acc:"))
async def cb_partner_acc(callback: CallbackQuery) -> None:
    if not callback.from_user or not callback.message:
        return
    _, s_id_s, t_id_s = callback.data.split(":")
    s_id, t_id = int(s_id_s), int(t_id_s)
    if callback.from_user.id != t_id:
        await callback.answer("Ответить может только тот, кому предложили!", show_alert=True)
        return
    with get_conn() as conn:
        conn.execute("UPDATE users SET partner_id = ? WHERE user_id = ?", (t_id, s_id))
        conn.execute("UPDATE users SET partner_id = ? WHERE user_id = ?", (s_id, t_id))
        s_row = conn.execute("SELECT full_name FROM users WHERE user_id = ?", (s_id,)).fetchone()
    s_name = s_row["full_name"] if s_row else "Игрок"
    await callback.message.edit_text(
        f"💍 <b>{html.escape(s_name)}</b> и <b>{html.escape(callback.from_user.full_name)}</b> теперь официальная пара в MLBB-профиле!"
    )
    await callback.answer("Поздравляем!")


@router.callback_query(F.data.startswith("partner_dec:"))
async def cb_partner_dec(callback: CallbackQuery) -> None:
    if not callback.from_user or not callback.message:
        return
    _, _, t_id_s = callback.data.split(":")
    if callback.from_user.id != int(t_id_s):
        await callback.answer("Это не твоё приглашение.", show_alert=True)
        return
    await callback.message.edit_text("💔 Предложение пары отклонено.")
    await callback.answer()


@router.message(Command("top_pop"))
async def cmd_top_pop(message: Message) -> None:
    with get_conn() as conn:
        rows = conn.execute(
            "SELECT full_name, popularity, roses_count FROM users ORDER BY popularity DESC LIMIT 10"
        ).fetchall()
    if not rows:
        await message.answer("Пока рейтинг пуст.")
        return
    lines = ["❤️ <b>Топ популярности чата (как в MLBB):</b>\n"]
    for i, r in enumerate(rows, 1):
        lines.append(
            f"{i}. <b>{html.escape(r['full_name'])}</b> — {r['popularity']} ❤️ (🌹 {r['roses_count']})"
        )
    await message.answer("\n".join(lines))


@router.message(Command("top_quiz"))
async def cmd_top_quiz(message: Message) -> None:
    with get_conn() as conn:
        rows = conn.execute(
            "SELECT full_name, quiz_score FROM users ORDER BY quiz_score DESC LIMIT 10"
        ).fetchall()
    if not rows:
        await message.answer("Пока рейтинг викторины пуст.")
        return
    lines = ["🧠 <b>Топ знатоков MLBB:</b>\n"]
    for i, r in enumerate(rows, 1):
        lines.append(f"{i}. <b>{html.escape(r['full_name'])}</b> — {r['quiz_score']} очков")
    await message.answer("\n".join(lines))


# Быстрые текстовые триггеры в чате (в reply на сообщение)
@router.message(F.text.lower().in_({"+роза", "+розочка", "розочка", "🌹"}))
async def text_rose(message: Message) -> None:
    if message.reply_to_message and message.reply_to_message.from_user:
        await cmd_rose(message)


# ==============================================================================
# ОБРАБОТЧИКИ КНОПОК ГЛАВНОГО МЕНЮ
# ==============================================================================
@router.callback_query(F.data.startswith("menu:"))
async def cb_menu(callback: CallbackQuery) -> None:
    if not callback.from_user or not callback.message:
        return
    action = callback.data.split(":")[1]
    ensure_user(callback.from_user.id, callback.from_user.username, callback.from_user.full_name)

    if action == "heroes":
        await cmd_heroes(callback.message)
    elif action == "quiz":
        await send_quiz(callback.message)
    elif action == "party":
        await create_party_message(
            callback.message,
            callback.from_user.id,
            callback.from_user.full_name,
            "Ранг / Классика",
        )
    elif action == "status":
        buttons = [
            [InlineKeyboardButton(text=s, callback_data=f"setstatus:{i}")]
            for i, s in enumerate(PRESET_STATUSES)
        ]
        await callback.message.answer(
            "💬 <b>Выбери статус в чате</b> или напиши <code>/status твой текст</code>:",
            reply_markup=InlineKeyboardMarkup(inline_keyboard=buttons),
        )
    elif action == "profile":
        user = ensure_user(
            callback.from_user.id, callback.from_user.username, callback.from_user.full_name
        )
        await callback.message.answer(format_profile(user))
    elif action == "daily":
        user = ensure_user(
            callback.from_user.id, callback.from_user.username, callback.from_user.full_name
        )
        now = int(time.time())
        if now - user["last_daily"] < 20 * 3600:
            await callback.answer("⏳ Сегодня бонус уже получен!", show_alert=True)
            return
        with get_conn() as conn:
            conn.execute(
                "UPDATE users SET coins = coins + 30, last_daily = ? WHERE user_id = ?",
                (now, callback.from_user.id),
            )
        await callback.message.answer("🎁 <b>Ежедневный сундук MLBB:</b> +30 🪙 на розочки и подарки!")
    await callback.answer()


# ==============================================================================
# ЗАПУСК
# ==============================================================================
async def main() -> None:
    init_db()
    bot = Bot(token=BOT_TOKEN, default=DefaultBotProperties(parse_mode=ParseMode.HTML))
    dp = Dispatcher()
    dp.include_router(router)
    print("MLBB Telegram-бот запущен...")
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())