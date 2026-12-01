import asyncio
import logging
import os
from aiohttp.client_exceptions import ClientConnectorError
from aiogram import Bot, Dispatcher, F
from aiogram.client.session.middlewares.base import NextRequestMiddlewareType
from aiogram.exceptions import TelegramNetworkError
from aiogram.filters import CommandStart
from aiogram.methods import Response
from aiogram.methods.base import TelegramMethod, TelegramType
from aiogram.types import (
    Message,
    CallbackQuery,
    ErrorEvent,
    InlineKeyboardMarkup,
    InlineKeyboardButton,
)
from dotenv import load_dotenv

# .env fayldan tokenni yuklash
load_dotenv()
BOT_TOKEN = os.getenv("BOT_TOKEN")

if not BOT_TOKEN:
    raise ValueError("BOT_TOKEN topilmadi! .env faylini tekshiring.")

bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()


async def retry_connection_errors(
    make_request: NextRequestMiddlewareType[TelegramType],
    bot_instance: Bot,
    method: TelegramMethod[TelegramType],
) -> Response[TelegramType]:
    attempt = 0
    while True:
        try:
            return await make_request(bot_instance, method)
        except TelegramNetworkError as error:
            if not isinstance(error.__cause__, ClientConnectorError) or attempt >= 3:
                raise

            delay = 2**attempt
            logging.warning(
                "Telegram API so'roviga ulanish amalga oshmadi. "
                "%s soniyadan keyin qayta uriniladi (%s/3).",
                delay,
                attempt + 1,
            )
            await asyncio.sleep(delay)
            attempt += 1


bot.session.middleware.register(retry_connection_errors)


@dp.errors()
async def handle_telegram_network_error(event: ErrorEvent) -> bool | None:
    if isinstance(event.exception, TelegramNetworkError):
        logging.error(
            "Telegram API so'rovini yuborib bo'lmadi; tarmoqni tekshiring: %s",
            event.exception,
        )
        return True
    return None


# IT sohasiga oid savollar bazasi
QUESTIONS = [
    {
        "question": "1. HTML qisqartmasi nimani anglatadi?",
        "options": [
            "Hyper Text Markup Language",
            "High Tech Modern Language",
            "Hyperlink Text Management Language",
        ],
        "correct": 0,
    },
    {
        "question": "2. Python dasturlash tilida ro‘yxat (list) qaysi qavslar bilan yaratiladi?",
        "options": ["( )", "[ ]", "{ }"],
        "correct": 1,
    },
    {
        "question": "3. Kompyuterning vaqtinchalik tezkor xotirasi qanday ataladi?",
        "options": ["ROM", "SSD", "RAM"],
        "correct": 2,
    },
    {
        "question": "4. Veb-saytga kirganda '404' xatoligi nimani bildiradi?",
        "options": [
            "Server ishlamayapti",
            "Sahifa topilmadi",
            "Ruxsat etilmagan kirish",
        ],
        "correct": 1,
    },
    {
        "question": "5. Kod versiyalarini boshqarish uchun eng mashhur tizim qaysi?",
        "options": ["Git", "Docker", "Nginx"],
        "correct": 0,
    },
]

# Foydalanuvchilarning joriy holati va ballarini saqlash
user_sessions = {}


def get_question_keyboard(q_index: int) -> InlineKeyboardMarkup:
    options = QUESTIONS[q_index]["options"]
    buttons = [
        [InlineKeyboardButton(text=opt, callback_data=f"ans:{q_index}:{i}")]
        for i, opt in enumerate(options)
    ]
    return InlineKeyboardMarkup(inline_keyboard=buttons)


@dp.message(CommandStart())
async def cmd_start(message: Message):
    kb = InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="🚀 Testni boshlash", callback_data="start_quiz")]
        ]
    )
    await message.answer(
        "Salom! IT sohasiga oid qisqa test botiga xush kelibsiz.\n"
        f"Jami savollar soni: {len(QUESTIONS)} ta.",
        reply_markup=kb,
    )


@dp.callback_query(F.data == "start_quiz")
async def start_quiz(callback: CallbackQuery):
    user_id = callback.from_user.id
    user_sessions[user_id] = {"index": 0, "score": 0}

    q = QUESTIONS[0]
    await callback.message.edit_text(
        text=q["question"],
        reply_markup=get_question_keyboard(0),
    )
    await callback.answer()


@dp.callback_query(F.data.startswith("ans:"))
async def handle_answer(callback: CallbackQuery):
    user_id = callback.from_user.id
    session = user_sessions.get(user_id)

    if not session:
        await callback.answer("Testni boshlash uchun /start bosing.", show_alert=True)
        return

    _, q_idx_str, opt_idx_str = callback.data.split(":")
    q_idx, opt_idx = int(q_idx_str), int(opt_idx_str)

    # Eski tugma qayta bosilishining oldini olish
    if q_idx != session["index"]:
        await callback.answer("Bu savolga allaqachon javob berilgan.")
        return

    correct_idx = QUESTIONS[q_idx]["correct"]
    if opt_idx == correct_idx:
        session["score"] += 1
        feedback = "✅ To‘g‘ri!"
    else:
        correct_text = QUESTIONS[q_idx]["options"][correct_idx]
        feedback = f"❌ Noto‘g‘ri! To‘g‘ri javob: {correct_text}"

    session["index"] += 1

    # Keyingi savolga o‘tish yoki natijani chiqarish
    if session["index"] < len(QUESTIONS):
        next_q = QUESTIONS[session["index"]]
        await callback.message.edit_text(
            text=f"{feedback}\n\n{next_q['question']}",
            reply_markup=get_question_keyboard(session["index"]),
        )
    else:
        score = session["score"]
        total = len(QUESTIONS)
        percent = round((score / total) * 100)

        retry_kb = InlineKeyboardMarkup(
            inline_keyboard=[
                [InlineKeyboardButton(text="🔄 Qayta topshirish", callback_data="start_quiz")]
            ]
        )
        await callback.message.edit_text(
            text=(
                f"{feedback}\n\n"
                f"🏁 **Test yakunlandi!**\n"
                f"📊 Natijangiz: **{score} / {total}** ({percent}%)"
            ),
            parse_mode="Markdown",
            reply_markup=retry_kb,
        )
        user_sessions.pop(user_id, None)

    await callback.answer()


async def main():
    print("Bot ishga tushmoqda...")
    retry_delay = 1
    try:
        while True:
            try:
                await bot.me()
                break
            except TelegramNetworkError as error:
                logging.warning(
                    "Telegram API bilan aloqa yo'q: %s. %s soniyadan keyin qayta uriniladi.",
                    error,
                    retry_delay,
                )
                await asyncio.sleep(retry_delay)
                retry_delay = min(retry_delay * 2, 30)

        await dp.start_polling(bot, close_bot_session=False)
    finally:
        await bot.session.close()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\nBot to'xtatildi.")