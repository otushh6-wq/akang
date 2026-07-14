from aiogram import Router, F
from aiogram.filters import CommandStart, CommandObject
from aiogram.types import Message, CallbackQuery
from aiogram.exceptions import TelegramBadRequest

import database as db
from config import config
from keyboards import main_menu, profile_menu, subscription_keyboard

router = Router()


@router.callback_query(F.data == "check_subscription")
async def check_subscription(callback: CallbackQuery):
    """Majburiy obuna: «✅ Tekshirish» tugmasi bosilganda obunani qayta tekshiradi."""
    channel = config.required_channel
    if not channel:
        await callback.answer()
        return

    try:
        member = await callback.bot.get_chat_member(channel, callback.from_user.id)
        subscribed = member.status not in ("left", "kicked")
    except TelegramBadRequest:
        subscribed = True

    if subscribed:
        if callback.message:
            await callback.message.delete()
            await callback.message.answer(
                "✅ Obuna tasdiqlandi! Botdan bemalol foydalanishingiz mumkin.",
                reply_markup=main_menu,
            )
        await callback.answer("Rahmat! ✅")
    else:
        await callback.answer("❌ Hali obuna bo'lmagansiz. Avval kanalga obuna bo'ling.", show_alert=True)


@router.message(CommandStart())
async def cmd_start(message: Message, command: CommandObject):
    referrer_code = command.args  # /start <code>
    user = await db.get_or_create_user(
        telegram_id=message.from_user.id,
        username=message.from_user.username,
        referrer_code=referrer_code,
    )

    # majburiy obuna: /start bosilganda darhol tekshirib, kerak bo'lsa taklif qilamiz
    if config.required_channel and message.from_user.id not in config.admin_ids:
        try:
            member = await message.bot.get_chat_member(config.required_channel, message.from_user.id)
            if member.status in ("left", "kicked"):
                await message.answer(
                    f"📢 Botdan foydalanish uchun avval {config.required_channel} kanaliga obuna bo'ling.\n\n"
                    "Obuna bo'lgach «✅ Tekshirish» tugmasini bosing.",
                    reply_markup=subscription_keyboard(config.required_channel),
                )
                return
        except TelegramBadRequest:
            pass  # kanal sozlanmagan bo'lsa foydalanuvchini to'sib qo'ymaymiz

    text = (
        "👋 Xush kelibsiz!\n\n"
        "Vazifalarni bajaring va do'stlaringizni taklif qiling — "
        "yig'gan tangalaringizni CS2 skinlariga almashtiring.\n\n"
        f"💰 Balans: {user['balance']} tanga"
    )
    await message.answer(text, reply_markup=main_menu)


@router.message(F.text == "👤 Profil")
async def show_profile(message: Message):
    user = await db.get_user(message.from_user.id)
    if not user:
        user = await db.get_or_create_user(message.from_user.id, message.from_user.username, None)

    ref_count = await db.count_referrals(message.from_user.id)
    ref_code = db.encode_referral_code(message.from_user.id)
    bot_username = (await message.bot.get_me()).username

    text = (
        f"👤 Profil\n\n"
        f"ID: {user['telegram_id']}\n"
        f"💰 Balans: {user['balance']} tanga\n"
        f"🤝 Takliflar: {ref_count}\n"
        f"🔗 Referal havola: https://t.me/{bot_username}?start={ref_code}\n\n"
        f"Trade-URL: {user['trade_url'] or 'kiritilmagan ⚠️'}"
    )
    await message.answer(text, reply_markup=profile_menu)
