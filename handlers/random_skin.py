"""
🎲 Tasodifiy skin ("случайные скины").

MUHIM CHEKLOV: bu o'yinga FAQAT admin qo'lda belgilagan skinlar
(skins.in_random_pool = 1) tushadi. Qimmat skinlar bu yerda hech qachon
chiqmaydi — admin faqat arzon skinlarni pool'ga qo'shadi.

Narx belgilangan (RANDOM_SKIN_PRICE, standart 300 tanga), yutuq esa
pool'dagi skinlardan tasodifiy tanlanadi.
"""
from aiogram import Router, F
from aiogram.types import Message, CallbackQuery

import database as db
from config import config
from keyboards import random_skin_confirm
from steam_worker import send_skin_to_user

router = Router()


@router.message(F.text == "🎲 Tasodifiy skin")
async def show_random_skin(message: Message):
    pool_count = await db.count_random_pool()
    if pool_count == 0:
        await message.answer("🎲 Tasodifiy skin o'yini hozircha mavjud emas. Keyinroq urinib ko'ring!")
        return

    user = await db.get_user(message.from_user.id)
    if not user:
        user = await db.get_or_create_user(message.from_user.id, message.from_user.username, None)

    text = (
        "🎲 Tasodifiy skin\n\n"
        f"Narxi: {config.random_skin_price} tanga\n"
        f"Pool'dagi skinlar soni: {pool_count} ta\n\n"
        "Omadingizni sinang — to'plamdagi skinlardan bittasi tasodifiy sizniki bo'ladi!\n\n"
        f"💰 Balansingiz: {user['balance']} tanga"
    )
    await message.answer(text, reply_markup=random_skin_confirm)


@router.callback_query(F.data == "random_cancel")
async def cancel_random(callback: CallbackQuery):
    await callback.message.delete()
    await callback.answer("Bekor qilindi.")


@router.callback_query(F.data == "random_confirm")
async def confirm_random(callback: CallbackQuery):
    user_id = callback.from_user.id
    user = await db.get_user(user_id)

    if not user:
        await callback.answer("Avval /start bosing.", show_alert=True)
        return
    if not user["trade_url"]:
        await callback.answer(
            "❌ Avval /tradeurl orqali Steam trade-URL manzilingizni kiriting.", show_alert=True
        )
        return
    # faqat admin belgilagan pool'dan tasodifiy skin tanlaymiz
    skin = await db.draw_random_skin()
    if not skin:
        await callback.answer("🎲 Pool'da hozircha skin qolmadi. Keyinroq urinib ko'ring.", show_alert=True)
        return

    # pulni va qoldiqni ATOMIK yechamiz — tugma ikki marta tez bosilsa ham
    # balans minusga tushmaydi va ikki marta yutib bo'lmaydi
    if not await db.try_charge_user(user_id, config.random_skin_price):
        await callback.answer("❌ Balansda mablag' yetarli emas.", show_alert=True)
        return
    if not await db.try_decrement_stock(skin["id"]):
        # oxirgi dona boshqa o'yinchiga ketib bo'lgan — pulni qaytaramiz
        await db.update_balance(user_id, config.random_skin_price)
        await callback.answer("🎲 Bu skin hozirgina tugadi, qayta urinib ko'ring.", show_alert=True)
        return
    order_id = await db.create_order(user_id, skin["id"], config.random_skin_price, source="random")

    await callback.message.edit_text(
        f"🎉 Tabriklaymiz! Sizga tushdi:\n\n"
        f"🔫 {skin['name']}\n"
        f"Sifat: {skin['quality'] or '-'}\n\n"
        f"⏳ Buyurtma #{order_id} — Steam orqali yuborilmoqda..."
    )
    await callback.answer("🎲 Omadli!")

    ok, info = await send_skin_to_user(skin["steam_asset_id"], user["trade_url"])

    if ok:
        await db.update_order_status(order_id, "sent", trade_offer_id=info)
        await callback.message.answer(
            f"✅ Buyurtma #{order_id} yuborildi!\nSteam'da trade taklifini qabul qiling."
        )
    else:
        # xatolik — pulni va qoldiqni qaytaramiz
        await db.update_order_status(order_id, "failed")
        await db.update_balance(user_id, config.random_skin_price)
        await db.restock(skin["id"])
        await callback.message.answer(
            f"❌ Buyurtma #{order_id} yuborilmadi ({info}).\nTangalaringiz balansga qaytarildi."
        )
