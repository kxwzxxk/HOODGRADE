
import os
import sqlite3
import random
from datetime import date

from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    Application,
    CommandHandler,
    CallbackQueryHandler,
    ContextTypes
)

TOKEN = os.getenv("BOT_TOKEN")
DB = "hoodgrade.db"

ITEMS = [
    ("AK-47 | Redline", "Редкий", 2500),
    ("AWP | Asiimov", "Тайный", 7000),
    ("M4A1 | Hyper Beast", "Засекреченный", 4500),
    ("Glock-18 | Fade", "Тайный", 6000),
    ("USP-S | Orion", "Засекреченный", 3500),
    ("Desert Eagle | Blaze", "Тайный", 8000),
]

def init_db():
    with sqlite3.connect(DB) as con:
        con.execute("""
            CREATE TABLE IF NOT EXISTS users (
                user_id INTEGER PRIMARY KEY,
                balance INTEGER DEFAULT 3000,
                last_spin TEXT DEFAULT ''
            )
        """)
        con.execute("""
            CREATE TABLE IF NOT EXISTS inventory (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER,
                item TEXT,
                rarity TEXT,
                value INTEGER
            )
        """)

def ensure_user(user_id):
    with sqlite3.connect(DB) as con:
        con.execute(
            "INSERT OR IGNORE INTO users (user_id) VALUES (?)",
            (user_id,)
        )

def menu():
    return InlineKeyboardMarkup([
        [
            InlineKeyboardButton("📦 КЕЙСЫ", callback_data="cases"),
            InlineKeyboardButton("⬆️ АПГРЕЙДЕР", callback_data="upgrade")
        ],
        [
            InlineKeyboardButton("🎡 РУЛЕТКА", callback_data="roulette"),
            InlineKeyboardButton("🎒 ИНВЕНТАРЬ", callback_data="inventory")
        ],
        [
            InlineKeyboardButton("👤 ПРОФИЛЬ", callback_data="profile")
        ]
    ])

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    ensure_user(user.id)

    await update.message.reply_text(
        "🔴 HOODGRADE\n"
        "━━━━━━━━━━━━━━\n"
        "Добро пожаловать в мир скинов!\n\n"
        "Выбирай режим:",
        reply_markup=menu()
    )

async def buttons(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()

    uid = q.from_user.id
    ensure_user(uid)

    if q.data == "menu":
        await q.edit_message_text(
            "🔴 HOODGRADE\n\nВыбирай режим:",
            reply_markup=menu()
        )

    elif q.data == "profile":
        with sqlite3.connect(DB) as con:
            balance = con.execute(
                "SELECT balance FROM users WHERE user_id=?",
                (uid,)
            ).fetchone()[0]

            count = con.execute(
                "SELECT COUNT(*) FROM inventory WHERE user_id=?",
                (uid,)
            ).fetchone()[0]

        await q.edit_message_text(
            f"👤 ТВОЙ ПРОФИЛЬ\n\n"
            f"🆔 ID: {uid}\n"
            f"💰 Баланс: {balance} HG\n"
            f"🎒 Предметов: {count}",
            reply_markup=back()
        )

    elif q.data == "cases":
        await q.edit_message_text(
            "📦 КЕЙС HOOD\n\n"
            "Стоимость: 1000 HG\n"
            "Внутри находятся случайные скины.\n\n"
            "Открытие кейса использует виртуальные монеты.",
            reply_markup=InlineKeyboardMarkup([
                [InlineKeyboardButton("🔓 ОТКРЫТЬ — 1000 HG",
                                      callback_data="open_case")],
                [InlineKeyboardButton("⬅️ НАЗАД", callback_data="menu")]
            ])
        )

    elif q.data == "open_case":
        with sqlite3.connect(DB) as con:
            balance = con.execute(
                "SELECT balance FROM users WHERE user_id=?",
                (uid,)
            ).fetchone()[0]

            if balance < 1000:
                await q.edit_message_text(
                    "❌ Недостаточно HG!",
                    reply_markup=back()
                )
                return

            con.execute(
                "UPDATE users SET balance=balance-1000 WHERE user_id=?",
                (uid,)
            )

            item = random.choices(
                ITEMS,
                weights=[35, 5, 20, 8, 20, 12]
            )[0]

            con.execute(
                "INSERT INTO inventory (user_id,item,rarity,value) "
                "VALUES (?,?,?,?)",
                (uid, item[0], item[1], item[2])
            )

        await q.edit_message_text(
            "🎉 КЕЙС ОТКРЫТ!\n\n"
            f"🎁 {item[0]}\n"
            f"💎 Редкость: {item[1]}\n"
            f"💰 Стоимость: {item[2]} HG",
            reply_markup=InlineKeyboardMarkup([
                [InlineKeyboardButton("📦 ЕЩЁ КЕЙС",
                                      callback_data="cases")],
                [InlineKeyboardButton("🎒 ИНВЕНТАРЬ",
                                      callback_data="inventory")],
                [InlineKeyboardButton("🏠 МЕНЮ",
                                      callback_data="menu")]
            ])
        )

    elif q.data == "inventory":
        with sqlite3.connect(DB) as con:
            rows = con.execute(
                "SELECT item, rarity, value FROM inventory "
                "WHERE user_id=? ORDER BY id DESC LIMIT 15",
                (uid,)
            ).fetchall()

        if not rows:
            message = "🎒 ИНВЕНТАРЬ\n\nПока здесь пусто."
        else:
            message = "🎒 ТВОЙ ИНВЕНТАРЬ\n\n"
            for item, rarity, value in rows:
                message += f"• {item} | {rarity} | {value} HG\n"

        await q.edit_message_text(message, reply_markup=back())

    elif q.data == "roulette":
        today = date.today().isoformat()

        with sqlite3.connect(DB) as con:
            row = con.execute(
                "SELECT last_spin FROM users WHERE user_id=?",
                (uid,)
            ).fetchone()

            if row[0] == today:
                await q.edit_message_text(
                    "🎡 Ты уже использовал бесплатную рулетку сегодня. "
                    "Возвращайся завтра!",
                    reply_markup=back()
                )
                return

            reward = random.choices(
                ["coins", "item"],
                weights=[75, 25]
            )[0]

            con.execute(
                "UPDATE users SET last_spin=? WHERE user_id=?",
                (today, uid)
            )

            if reward == "coins":
                amount = random.choice([250, 500, 1000])
                con.execute(
                    "UPDATE users SET balance=balance+? WHERE user_id=?",
                    (amount, uid)
                )
                result = f"💰 Тебе выпало {amount} HG!"
            else:
                item = random.choice(ITEMS)
                con.execute(
                    "INSERT INTO inventory (user_id,item,rarity,value) "
                    "VALUES (?,?,?,?)",
                    (uid, item[0], item[1], item[2])
                )
                result = f"🎁 Тебе выпал скин: {item[0]}!"

        await q.edit_message_text(
            "🎡 РУЛЕТКА HOODGRADE\n\n"
            f"{result}\n\n"
            "Следующая бесплатная попытка — завтра.",
            reply_markup=back()
        )

    elif q.data == "upgrade":
        await q.edit_message_text(
            "⬆️ АПГРЕЙДЕР\n\n"
            "Система улучшения скинов готовится к запуску.",
            reply_markup=back()
        )

def back():
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("⬅️ В МЕНЮ", callback_data="menu")]
    ])

def main():
    if not TOKEN:
        raise RuntimeError("Не задан BOT_TOKEN в переменных окружения.")

    init_db()

    app = Application.builder().token(TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CallbackQueryHandler(buttons))

    print("HOODGRADE запущен!")
    app.run_polling()

if __name__ == "__main__":
    main()
      
