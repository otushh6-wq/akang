from aiogram import Router, F
from aiogram.types import Message

import database as db
from config import config

router = Router()


@router.message(F.text == "🤝 Referal")
async def show_referral(message: Message):
    ref_count = await db.count_referrals(message.from_user.id)
    ref_code = db.encode_referral_code(message.from_user.id)
    bot_username = (await message.bot.get_me()).username
    link = f"https://t.me/{bot_username}?start={ref_code}"

    text = (
        f"🤝 Referal dasturi\n\n"
        f"Do'stingiz sizning havolangiz orqali kirsa va kamida 1 ta vazifani bajarsa — "
        f"sizga {config.referral_bonus_referrer} tanga, unga esa {config.referral_bonus_referred} tanga beriladi.\n\n"
        f"👥 Taklif qilinganlar: {ref_count}\n"
        f"🔗 Sizning havolangiz:\n{link}"
    )
    await message.answer(text)
