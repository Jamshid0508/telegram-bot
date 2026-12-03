import hmac
import os

from aiogram.types import Update
from fastapi import FastAPI, HTTPException, Request

from bot import dp, get_bot


app = FastAPI()


@app.get("/")
async def health_check() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/api/webhook")
async def telegram_webhook(request: Request) -> dict[str, bool]:
    secret = os.getenv("WEBHOOK_SECRET")
    if not secret:
        raise HTTPException(
            status_code=500,
            detail="WEBHOOK_SECRET environment variable is required.",
        )

    provided_secret = request.headers.get("X-Telegram-Bot-Api-Secret-Token", "")
    if not hmac.compare_digest(provided_secret, secret):
        raise HTTPException(status_code=401, detail="Invalid webhook secret.")

    bot = get_bot()
    update = Update.model_validate(await request.json(), context={"bot": bot})
    await dp.feed_update(bot, update)
    return {"ok": True}
