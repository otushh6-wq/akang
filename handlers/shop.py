from aiogram import Router, F
from aiogram.types import Message, CallbackQuery

import database as db
from keyboards import shop_keyboard, shop_filter_keyboard, confirm_purchase_keyboard
from steam_worker import send_skin_to_user

router = Router()

# Har bir foydalanuvchining tanlangan kategoriyalari (xotirada saqlanadi).
# Bot qayta ishga tushsa filtr tozalanadi — bu muammo emas, foydalanuvchi qayta tanlaydi.
_user_filters: dict[int, set[str]] = {}


def _get_filter(user_id: int) -> list[str] | None:
    cats = _user_filters.get(user_id)
    return sorted(cats) if cats else None


def _skin_caption(skin: dict, filter_cats: list[str] | None = None) -> str:
    text = (
        f"🔫 {skin['name']}\n"
        f"Sifat: {skin['quality'] or '-'}\n"
        f"Narx: {skin['price']} tanga\n"
        f"Qoldiq: {skin['stock']}"
    )
    if filter_cats:
        text += f"\n\n🔍 Filtr: {', '.join(filter_cats)}"
    return text


@router.message(F.text == "🛒 Do'kon")
async def show_shop(message: Message):
    # do'konga qayta kirganda eski filtrni tozalaymiz — chalkashlik bo'lmasin
    _user_filters.pop(message.from_user.id, None)
    skin, total = await db.list_skins(offset=0)
    if not skin:
        await message.answer("Do'konda hozircha mahsulot yo'q.")
        return
    await message.answer(_skin_caption(skin), reply_markup=shop_keyboard(skin["id"], 0, total))


@router.callback_query(F.data.startswith("shop_nav:"))
async def navigate_shop(callback: CallbackQuery):
    offset = int(callback.data.split(":")[1])
    cats = _get_filter(callback.from_user.id)
    skin, total = await db.list_skins(offset=offset, categories=cats)
    if not skin:
        await callback.answer()
        return
    offset = offset % total
    await callback.message.edit_text(
        _skin_caption(skin, cats),
        reply_markup=shop_keyboard(skin["id"], offset, total, filter_active=bool(cats)),
    )
    await callback.answer()


# ---------------- Kategoriya filtri ----------------

@router.callback_query(F.data == "shop_filter")
async def open_filter(callback: CallbackQuery):
    categories = await db.list_skin_categories()
    if not categories:
        await callback.answer("Hozircha kategoriyalar yo'q.", show_alert=True)
        return
    selected = _user_filters.get(callback.from_user.id, set())
    await callback.message.edit_text(
        "🔍 Kategoriyalarni tanlang (bir nechtasini tanlash mumkin),\n"
        "so'ng «Ko'rsatish» tugmasini bosing:",
        reply_markup=shop_filter_keyboard(categories, selected),
    )
    await callback.answer()


@router.callback_query(F.data == "noop")
async def noop_button(callback: CallbackQuery):
    """Sahifa ko'rsatkichi (1/54) bosilganda spinner osilib qolmasligi uchun."""
    await callback.answer()


@router.callback_query(F.data.startswith("filter_toggle:"))
async def toggle_filter(callback: CallbackQuery):
    # callback_data'da kategoriya indeksi keladi (64 bayt limiti tufayli)
    categories = await db.list_skin_categories()
    try:
        idx = int(callback.data.split(":", 1)[1])
        cat = categories[idx]
    except (ValueError, IndexError):
        await callback.answer("Kategoriya topilmadi, filtrni qayta oching.", show_alert=True)
        return

    selected = _user_filters.setdefault(callback.from_user.id, set())
    if cat in selected:
        selected.discard(cat)
    else:
        selected.add(cat)

    try:
        await callback.message.edit_reply_markup(
            reply_markup=shop_filter_keyboard(categories, selected)
        )
    except Exception:
        pass  # markup o'zgarmagan bo'lsa Telegram xato beradi — e'tiborsiz
    await callback.answer(f"{'✅' if cat in selected else '☑️'} {cat}")


@router.callback_query(F.data == "filter_clear")
async def clear_filter(callback: CallbackQuery):
    _user_filters.pop(callback.from_user.id, None)
    categories = await db.list_skin_categories()
    try:
        await callback.message.edit_reply_markup(
            reply_markup=shop_filter_keyboard(categories, set())
        )
    except Exception:
        pass
    await callback.answer("Filtr tozalandi")


@router.callback_query(F.data == "filter_apply")
async def apply_filter(callback: CallbackQuery):
    cats = _get_filter(callback.from_user.id)
    skin, total = await db.list_skins(offset=0, categories=cats)
    if not skin:
        await callback.answer("Bu kategoriyalarda skin topilmadi.", show_alert=True)
        return
    await callback.message.edit_text(
        _skin_caption(skin, cats),
        reply_markup=shop_keyboard(skin["id"], 0, total, filter_active=bool(cats)),
    )
    await callback.answer()


@router.callback_query(F.data.startswith("buy:"))
async def ask_confirm(callback: CallbackQuery):
    skin_id = int(callback.data.split(":")[1])
    skin = await db.get_skin(skin_id)
    if not skin or skin["stock"] <= 0:
        await callback.answer("Bu mahsulot tugagan.", show_alert=True)
        return
    await callback.message.answer(
        f"{_skin_caption(skin)}\n\nSotib olishni tasdiqlaysizmi?",
        reply_markup=confirm_purchase_keyboard(skin_id),
    )
    await callback.answer()


@router.callback_query(F.data == "buy_cancel")
async def cancel_buy(callback: CallbackQuery):
    await callback.message.delete()
    await callback.answer("Bekor qilindi.")


@router.callback_query(F.data.startswith("buy_confirm:"))
async def confirm_buy(callback: CallbackQuery):
    skin_id = int(callback.data.split(":")[1])
    user_id = callback.from_user.id

    user = await db.get_user(user_id)
    skin = await db.get_skin(skin_id)

    if not user:
        await callback.answer("Avval /start bosing.", show_alert=True)
        return
    if not skin or skin["stock"] <= 0:
        await callback.answer("Bu mahsulot tugagan.", show_alert=True)
        return
    if not user["trade_url"]:
        await callback.answer(
            "❌ Avval /tradeurl orqali Steam trade-URL manzilingizni kiriting.", show_alert=True
        )
        return

    # 1) pulni va qoldiqni ATOMIK yechamiz — tugma ikki marta tez bosilsa ham
    # balans minusga tushmaydi va oxirgi donani ikki kishi ololmaydi
    if not await db.try_charge_user(user_id, skin["price"]):
        await callback.answer("❌ Balansda mablag' yetarli emas.", show_alert=True)
        return
    if not await db.try_decrement_stock(skin_id):
        # qoldiq boshqa xaridorga ketib bo'lgan — pulni qaytaramiz
        await db.update_balance(user_id, skin["price"])
        await callback.answer("Bu mahsulot hozirgina tugadi.", show_alert=True)
        return
    order_id = await db.create_order(user_id, skin_id, skin["price"])

    await callback.message.edit_text(
        f"⏳ Buyurtma #{order_id} qabul qilindi, Steam orqali yuborilmoqda..."
    )
    await callback.answer()

    # 2) Steam ishchi botga topshiramiz (bu funksiya asosiy oqimni bloklamasligi uchun
    # amalda alohida navbat/worker orqali chaqiriladi, bu yerda soddalik uchun to'g'ridan-to'g'ri)
    ok, info = await send_skin_to_user(skin["steam_asset_id"], user["trade_url"])

    if ok:
        await db.update_order_status(order_id, "sent", trade_offer_id=info)
        await callback.message.answer(
            f"✅ Buyurtma #{order_id} yuborildi!\nSteam'da trade taklifini qabul qiling."
        )
    else:
        # xatolik bo'lsa — pulni va qoldiqni qaytaramiz
        await db.update_order_status(order_id, "failed")
        await db.update_balance(user_id, skin["price"])
        await db.restock(skin_id)
        await callback.message.answer(
            f"❌ Buyurtma #{order_id} yuborilmadi ({info}).\nTangalaringiz balansga qaytarildi."
        )
