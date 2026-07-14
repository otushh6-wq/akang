"""
Balans to'ldirish — 2 xil usul:

1) 💳 So'm (karta orqali, qo'lda tasdiqlanadi):
   - Foydalanuvchi tayyor paketni tanlaydi (masalan 100 000 so'm → 80 000 tanga)
   - Bot karta raqamini va NOYOB summani ko'rsatadi (masalan 100 000 so'm paketi
     uchun 100 047 so'm — shu orqali admin bank ilovasida aynan shu to'lovni topa oladi)
   - Foydalanuvchi to'laydi, chek skrinshotini yuboradi
   - Admin tasdiqlasa — paketda ko'rsatilgan TANGA balansga qo'shiladi

2) ⭐ Telegram Stars (avtomatik):
   - Foydalanuvchi Stars paketini tanlaydi (masalan 100 ⭐ → 8 500 tanga)
   - Bot Telegram'ning o'z to'lov oynasini (invoice, XTR valyutasi) ochadi
   - To'lov muvaffaqiyatli bo'lishi bilan tanga AVTOMATIK qo'shiladi — admin kerak emas
   - Kerak bo'lsa admin keyinchalik refund qila oladi (admin panel → Stars refund)

Barcha paketlar payment_packages jadvalida saqlanadi — admin panel orqali
kodga tegmasdan narxlarni o'zgartirish mumkin.
"""
import random

from aiogram import Router, F
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import (
    Message,
    CallbackQuery,
    LabeledPrice,
    PreCheckoutQuery,
)

import database as db
from config import config
from keyboards import (
    main_menu,
    payment_method_keyboard,
    packages_keyboard,
    topup_confirm_keyboard,
    topup_admin_review_keyboard,
)

router = Router()


class TopupState(StatesGroup):
    waiting_screenshot = State()


def _fmt(n: int) -> str:
    return f"{n:,}".replace(",", " ")


METHOD_CHOICE_TEXT = (
    "💰 Balansni qanday to'ldirmoqchisiz?\n\n"
    "💳 So'm — kartaga o'tkazma orqali (admin tasdiqlaydi, 5-30 daqiqa)\n"
    "⭐ Telegram Stars — bir zumda, avtomatik"
)


# ---------------- 1-qadam: to'lov usulini tanlash ----------------

@router.message(F.text == "💳 Hisob to'ldirish")
async def choose_payment_method(message: Message, state: FSMContext):
    await state.clear()
    await message.answer(METHOD_CHOICE_TEXT, reply_markup=payment_method_keyboard)


@router.callback_query(F.data == "paymethod:cancel")
async def cancel_method_choice(callback: CallbackQuery, state: FSMContext):
    await state.clear()
    await callback.message.edit_text("Bekor qilindi.")
    await callback.message.answer("Asosiy menyu:", reply_markup=main_menu)
    await callback.answer()


@router.callback_query(F.data.startswith("paymethod:"))
async def show_packages(callback: CallbackQuery):
    method = callback.data.split(":")[1]  # 'uzs' | 'stars'
    packages = await db.list_payment_packages(method)
    if not packages:
        await callback.answer("Hozircha bu usul uchun paketlar mavjud emas.", show_alert=True)
        return

    if method == "uzs":
        text = "💳 So'm orqali to'ldirish\n\nPaketni tanlang (to'lov → olinadigan tanga):"
    else:
        text = "⭐ Telegram Stars orqali to'ldirish\n\nPaketni tanlang (stars → olinadigan tanga):"

    await callback.message.edit_text(text, reply_markup=packages_keyboard(packages, method))
    await callback.answer()


@router.callback_query(F.data == "pkg_back")
async def back_to_methods(callback: CallbackQuery):
    await callback.message.edit_text(METHOD_CHOICE_TEXT, reply_markup=payment_method_keyboard)
    await callback.answer()


# ---------------- 2-qadam: paket tanlandi ----------------

@router.callback_query(F.data.startswith("pkg:"))
async def package_selected(callback: CallbackQuery):
    package_id = int(callback.data.split(":")[1])
    package = await db.get_payment_package(package_id)
    if not package or not package["active"]:
        await callback.answer("Bu paket endi mavjud emas.", show_alert=True)
        return

    if package["payment_method"] == "uzs":
        await start_uzs_flow(callback, package)
    else:
        await start_stars_flow(callback, package)


# ---------------- So'm (karta) oqimi ----------------

async def start_uzs_flow(callback: CallbackQuery, package: dict):
    amount = package["amount"]
    coins = package["coins"]

    # bank tarixida ajratib olish uchun tasodifiy 1-99 so'm qo'shamiz.
    # Boshqa kutilayotgan to'lov bilan bir xil chiqib qolmasligi uchun tekshiramiz.
    unique_amount = amount + random.randint(1, 99)
    for _ in range(20):
        if not await db.unique_amount_taken(unique_amount):
            break
        unique_amount = amount + random.randint(1, 99)

    topup_id = await db.create_topup(callback.from_user.id, amount, unique_amount, coins=coins)

    text = (
        f"📦 Tanlangan paket: {_fmt(amount)} so'm → {_fmt(coins)} tanga\n\n"
        f"💳 Quyidagi kartaga aynan {_fmt(unique_amount)} so'm o'tkazing:\n\n"
        f"Karta: {config.card_number}\n"
        f"Egasi: {config.card_owner}\n\n"
        f"⚠️ Summani AYNAN {_fmt(unique_amount)} so'm qilib yuboring — 1 so'm ortiq yoki "
        f"kam bo'lsa, to'lovingizni aniqlab bo'lmaydi.\n\n"
        f"To'lovni amalga oshirgach, pastdagi tugmani bosing."
    )
    await callback.message.edit_text(text, reply_markup=topup_confirm_keyboard(topup_id))
    await callback.answer()


@router.callback_query(F.data.startswith("topup_cancel:"))
async def cancel_topup(callback: CallbackQuery, state: FSMContext):
    topup_id = int(callback.data.split(":")[1])
    # bazada ham bekor qilamiz — aks holda noyob summa abadiy "band" bo'lib,
    # keyingi to'lovlar uchun ishlatib bo'lmay qolardi
    await db.cancel_topup(topup_id, callback.from_user.id)
    await state.clear()
    await callback.message.edit_text("Bekor qilindi.")
    await callback.message.answer("Asosiy menyu:", reply_markup=main_menu)
    await callback.answer()


@router.callback_query(F.data.startswith("topup_confirm:"))
async def ask_screenshot(callback: CallbackQuery, state: FSMContext):
    topup_id = int(callback.data.split(":")[1])
    # eski (bekor qilingan yoki allaqachon ko'rib chiqilgan) to'lov tugmasi
    # bosilsa — qayta chek qabul qilmaymiz
    topup = await db.get_topup(topup_id)
    if not topup or topup["user_id"] != callback.from_user.id or topup["status"] != "pending":
        await callback.answer("Bu to'lov allaqachon yakunlangan yoki bekor qilingan.", show_alert=True)
        return
    await state.update_data(topup_id=topup_id)
    await state.set_state(TopupState.waiting_screenshot)
    await callback.message.answer("📸 To'lov chekining skrinshotini (rasm) yuboring:")
    await callback.answer()


@router.message(TopupState.waiting_screenshot, F.photo)
async def receive_screenshot(message: Message, state: FSMContext):
    data = await state.get_data()
    topup_id = data.get("topup_id")
    if not topup_id:
        await message.answer("Xatolik yuz berdi, /start orqali qaytadan urinib ko'ring.")
        await state.clear()
        return

    file_id = message.photo[-1].file_id
    await db.attach_topup_screenshot(topup_id, file_id)
    topup = await db.get_topup(topup_id)
    await state.clear()

    await message.answer(
        "✅ Chek qabul qilindi. Adminlar tekshirib, balansingizni to'ldiradi. "
        "Odatda bu 5-30 daqiqa vaqt oladi.",
        reply_markup=main_menu,
    )

    caption = (
        f"🆕 Yangi to'lov #{topup_id}\n\n"
        f"Foydalanuvchi: {message.from_user.full_name} (@{message.from_user.username or '-'})\n"
        f"ID: {message.from_user.id}\n"
        f"Paket: {_fmt(topup['amount'])} so'm → {_fmt(topup['coins'])} tanga\n"
        f"Yuborilishi kerak bo'lgan summa: {_fmt(topup['unique_amount'])} so'm"
    )
    for admin_id in config.admin_ids:
        try:
            await message.bot.send_photo(
                admin_id, file_id, caption=caption, reply_markup=topup_admin_review_keyboard(topup_id)
            )
        except Exception:
            pass


@router.message(TopupState.waiting_screenshot)
async def wrong_content_type(message: Message):
    await message.answer("📸 Iltimos, chekning skrinshotini rasm sifatida yuboring (fayl emas).")


# ---------------- Telegram Stars oqimi ----------------

async def start_stars_flow(callback: CallbackQuery, package: dict):
    stars_amount = package["amount"]
    coins = package["coins"]

    # oldindan 'pending' yozuv yaratamiz — successful_payment kelganda
    # payload orqali aynan shu yozuvni topib 'paid' qilamiz
    topup_id = await db.create_stars_topup(callback.from_user.id, stars_amount, coins)

    await callback.message.edit_text(
        f"📦 Tanlangan paket: {_fmt(stars_amount)} ⭐ → {_fmt(coins)} tanga\n\n"
        f"Quyidagi to'lov oynasi orqali to'lovni yakunlang. "
        f"To'lov muvaffaqiyatli bo'lishi bilan tanga avtomatik qo'shiladi."
    )

    # Telegram Stars uchun: currency = "XTR", provider_token KERAK EMAS
    await callback.bot.send_invoice(
        chat_id=callback.from_user.id,
        title=f"{_fmt(coins)} tanga",
        description=f"{_fmt(stars_amount)} ⭐ evaziga {_fmt(coins)} tanga olasiz",
        payload=f"stars_topup:{topup_id}",
        currency="XTR",
        prices=[LabeledPrice(label=f"{_fmt(coins)} tanga", amount=stars_amount)],
    )
    await callback.answer()


@router.pre_checkout_query()
async def process_pre_checkout(pre_checkout_query: PreCheckoutQuery):
    """
    Telegram to'lovdan OLDIN botdan ruxsat so'raydi. 10 soniya ichida javob
    berilmasa to'lov bekor bo'ladi. Payload'ni tekshirib, yozuv haqiqatan
    mavjud, aynan shu foydalanuvchiniki va hali to'lanmagan bo'lsa — ruxsat beramiz.
    """
    payload = pre_checkout_query.invoice_payload or ""
    if not payload.startswith("stars_topup:"):
        await pre_checkout_query.answer(ok=False, error_message="Noto'g'ri to'lov ma'lumoti.")
        return

    try:
        topup_id = int(payload.split(":")[1])
    except (IndexError, ValueError):
        await pre_checkout_query.answer(ok=False, error_message="Noto'g'ri to'lov ma'lumoti.")
        return

    topup = await db.get_topup(topup_id)
    if (
        not topup
        or topup["payment_method"] != "stars"
        or topup["status"] != "pending"
        or topup["user_id"] != pre_checkout_query.from_user.id
        or topup["amount"] != pre_checkout_query.total_amount
    ):
        await pre_checkout_query.answer(
            ok=False,
            error_message="Bu to'lov eskirgan yoki allaqachon yakunlangan. Qaytadan paket tanlang.",
        )
        return

    await pre_checkout_query.answer(ok=True)


@router.message(F.successful_payment)
async def process_successful_payment(message: Message):
    """
    To'lov muvaffaqiyatli yakunlandi. ATOMIK ravishda:
    - topup 'paid' bo'ladi (takroriy xabar kelsa ham balans 2 marta to'lmaydi)
    - telegram_payment_charge_id saqlanadi (refund uchun SHART)
    - foydalanuvchi balansiga tanga qo'shiladi
    """
    sp = message.successful_payment
    payload = sp.invoice_payload or ""
    if not payload.startswith("stars_topup:"):
        return

    try:
        topup_id = int(payload.split(":")[1])
    except (IndexError, ValueError):
        return

    result = await db.complete_stars_topup(
        topup_id, message.from_user.id, sp.telegram_payment_charge_id
    )
    if not result:
        # allaqachon qayta ishlangan (takroriy update) — jim o'tamiz
        return

    user = await db.get_user(message.from_user.id)
    await message.answer(
        f"✅ To'lov muvaffaqiyatli!\n\n"
        f"⭐ To'landi: {_fmt(result['amount'])} stars\n"
        f"💰 Qo'shildi: {_fmt(result['coins'])} tanga\n"
        f"💳 Yangi balans: {_fmt(user['balance'])} tanga",
        reply_markup=main_menu,
    )

    # adminlarga xabar (nazorat uchun)
    note = (
        f"⭐ Stars to'lovi #{topup_id}\n\n"
        f"Foydalanuvchi: {message.from_user.full_name} (@{message.from_user.username or '-'})\n"
        f"ID: {message.from_user.id}\n"
        f"To'landi: {_fmt(result['amount'])} ⭐ → {_fmt(result['coins'])} tanga\n"
        f"Charge ID: {sp.telegram_payment_charge_id}\n\n"
        f"Kerak bo'lsa: Admin panel → ↩️ Stars refund → #{topup_id}"
    )
    for admin_id in config.admin_ids:
        try:
            await message.bot.send_message(admin_id, note)
        except Exception:
            pass


# Telegram qoidasi: pullik botlarda /paysupport buyrug'i bo'lishi shart
@router.message(F.text == "/paysupport")
async def pay_support(message: Message):
    await message.answer(
        "💬 To'lov bo'yicha yordam\n\n"
        "To'lov bilan bog'liq muammo bo'lsa, admin bilan bog'laning. "
        "Stars to'lovlari kerak bo'lganda qaytarilishi (refund) mumkin — "
        "buning uchun adminga to'lov raqamini (#ID) yuboring."
    )
