"""
Kunlik bonus: har 24 soatda bir marta bepul tanga.
Miqdor va oraliq .env orqali sozlanadi (DAILY_BONUS_AMOUNT, DAILY_BONUS_COOLDOWN).
"""
from aiogram import Router, F
from aiogram.types import Message

import database as db
from config import config

router = Router()


def _format_remaining(seconds: int) -> str:
    hours = seconds // 3600
    minutes = (seconds % 3600) // 60
    if hours > 0:
        return f"{hours} soat {minutes} daqiqa"
    return f"{minutes} daqiqa"


@router.message(F.text == "🎁 Kunlik bonus")
async def daily_bonus(message: Message):
    user = await db.get_user(message.from_user.id)
    if not user:
        user = await db.get_or_create_user(message.from_user.id, message.from_user.username, None)

    ok, remaining = await db.claim_daily_bonus(
        message.from_user.id,
        config.daily_bonus_amount,
        config.daily_bonus_cooldown,
    )

    if ok:
        updated = await db.get_user(message.from_user.id)
        await message.answer(
            f"🎁 Kunlik bonus olindi: +{config.daily_bonus_amount} tanga!\n"
            f"💰 Yangi balans: {updated['balance']} tanga\n\n"
            f"Ertaga yana keling 😉"
        )
    else:
        await message.answer(
            f"⏳ Kunlik bonusni allaqachon olgansiz.\n"
            f"Keyingi bonusgacha: {_format_remaining(remaining)}"
        )
