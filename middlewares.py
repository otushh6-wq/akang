"""
Global middleware'lar:
1. BanMiddleware — ban qilingan foydalanuvchilarni butunlay bloklaydi.
2. SubscriptionMiddleware — majburiy kanal obunasini tekshiradi.
   REQUIRED_CHANNEL .env da ko'rsatilgan bo'lsa, obuna bo'lmagan foydalanuvchi
   botning hech qanday funksiyasidan foydalana olmaydi.
Adminlar ikkala tekshiruvdan ham ozod.
"""
from typing import Any, Awaitable, Callable

from aiogram import BaseMiddleware
from aiogram.types import TelegramObject, Message, CallbackQuery
from aiogram.exceptions import TelegramBadRequest

import database as db
from config import config
from keyboards import subscription_keyboard


def _extract_user_id(event: TelegramObject) -> int | None:
    if isinstance(event, (Message, CallbackQuery)) and event.from_user:
        return event.from_user.id
    return None


def _is_successful_payment(event: TelegramObject) -> bool:
    """
    Telegram Stars to'lovi yakunlangani haqidagi xabar. Bu xabar HECH QACHON
    bloklanmasligi kerak — aks holda foydalanuvchining stars'i yechilib,
    tanga esa balansga qo'shilmay qolib ketadi.
    """
    return isinstance(event, Message) and event.successful_payment is not None


class BanMiddleware(BaseMiddleware):
    async def __call__(
        self,
        handler: Callable[[TelegramObject, dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: dict[str, Any],
    ) -> Any:
        user_id = _extract_user_id(event)
        if user_id is None or user_id in config.admin_ids:
            return await handler(event, data)

        # to'lov yakunlangan xabari har doim o'tadi — pul yo'qolmasligi uchun
        if _is_successful_payment(event):
            return await handler(event, data)

        user = await db.get_user(user_id)
        if user and user.get("banned"):
            if isinstance(event, CallbackQuery):
                await event.answer("🚫 Siz botdan foydalanishdan chetlatilgansiz.", show_alert=True)
            elif isinstance(event, Message):
                await event.answer("🚫 Siz botdan foydalanishdan chetlatilgansiz.")
            return  # handler chaqirilmaydi

        return await handler(event, data)


class SubscriptionMiddleware(BaseMiddleware):
    async def __call__(
        self,
        handler: Callable[[TelegramObject, dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: dict[str, Any],
    ) -> Any:
        channel = config.required_channel
        if not channel:
            return await handler(event, data)

        user_id = _extract_user_id(event)
        if user_id is None or user_id in config.admin_ids:
            return await handler(event, data)

        # /start va obuna tekshirish tugmasi har doim o'tadi —
        # aks holda foydalanuvchi umuman ro'yxatdan o'ta olmaydi
        if isinstance(event, Message) and event.text and event.text.startswith("/start"):
            return await handler(event, data)
        if isinstance(event, CallbackQuery) and event.data == "check_subscription":
            return await handler(event, data)
        # to'lov yakunlangan xabari har doim o'tadi — pul yo'qolmasligi uchun
        if _is_successful_payment(event):
            return await handler(event, data)

        bot = data["bot"]
        try:
            member = await bot.get_chat_member(channel, user_id)
            subscribed = member.status not in ("left", "kicked")
        except TelegramBadRequest:
            # kanal topilmadi yoki bot kanalga admin qilinmagan — foydalanuvchini bloklamaymiz
            subscribed = True

        if subscribed:
            return await handler(event, data)

        text = (
            f"📢 Botdan foydalanish uchun avval {channel} kanaliga obuna bo'ling.\n\n"
            "Obuna bo'lgach «✅ Tekshirish» tugmasini bosing."
        )
        if isinstance(event, CallbackQuery):
            await event.answer("❌ Avval kanalga obuna bo'ling!", show_alert=True)
            if event.message:
                await event.message.answer(text, reply_markup=subscription_keyboard(channel))
        elif isinstance(event, Message):
            await event.answer(text, reply_markup=subscription_keyboard(channel))
        return  # handler chaqirilmaydi
