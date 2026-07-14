from aiogram import Router, F
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import CallbackQuery, Message

import database as db
from filters import IsAdmin
from keyboards import (
    admin_menu,
    cancel_keyboard,
    task_type_keyboard,
    main_menu,
    random_pool_keyboard,
    balance_action_keyboard,
    ban_action_keyboard,
    admin_packages_keyboard,
    admin_package_edit_keyboard,
    admin_package_method_keyboard,
    stars_refund_keyboard,
)

router = Router()
router.message.filter(IsAdmin())
router.callback_query.filter(IsAdmin())


def _fmt(n: int) -> str:
    """1000000 -> '1 000 000' — o'qish oson bo'lishi uchun."""
    return f"{n:,}".replace(",", " ")


@router.message(Command("admin"))
async def open_admin_panel(message: Message):
    await message.answer("🛠 Admin panel", reply_markup=admin_menu)


@router.callback_query(F.data == "admin_cancel")
async def cancel_admin_flow(callback: CallbackQuery, state: FSMContext):
    await state.clear()
    await callback.message.answer("Bekor qilindi.", reply_markup=main_menu)
    await callback.answer()


@router.callback_query(F.data == "admin_stats")
async def show_stats(callback: CallbackQuery):
    s = await db.stats_summary()
    text = (
        "📊 Statistika\n\n"
        f"👥 Foydalanuvchilar: {s['users_count']}\n"
        f"💰 Umumiy balans (barcha userlarda): {_fmt(s['total_balance'])} tanga\n"
        f"✅ Yuborilgan buyurtmalar: {s['orders_sent']}\n"
        f"❌ Muvaffaqiyatsiz buyurtmalar: {s['orders_failed']}\n"
        f"🛒 Faol skinlar soni: {s['active_skins']}\n"
        f"💳 Jami so'm to'lovlari: {_fmt(s['total_topups'])} so'm\n"
        f"⭐ Jami Stars to'lovlari: {_fmt(s['total_stars'])} ⭐"
    )
    await callback.message.answer(text)
    await callback.answer()


@router.callback_query(F.data.startswith("topup_approve:"))
async def approve_topup(callback: CallbackQuery):
    topup_id = int(callback.data.split(":")[1])
    result = await db.approve_topup(topup_id)

    if not result:
        await callback.answer("Bu to'lov allaqachon ko'rib chiqilgan.", show_alert=True)
        return

    await callback.message.edit_caption(
        caption=(callback.message.caption or "") + "\n\n✅ TASDIQLANDI"
    )
    await callback.answer("Tasdiqlandi, balans to'ldirildi ✅")

    try:
        await callback.bot.send_message(
            result["user_id"],
            f"✅ To'lovingiz tasdiqlandi!\n"
            f"💳 To'lov: {_fmt(result['amount'])} so'm\n"
            f"💰 Balansingizga {_fmt(result['credited_coins'])} tanga qo'shildi.",
        )
    except Exception:
        pass


@router.callback_query(F.data.startswith("topup_reject:"))
async def reject_topup(callback: CallbackQuery):
    topup_id = int(callback.data.split(":")[1])
    result = await db.reject_topup(topup_id)

    if not result:
        await callback.answer("Bu to'lov allaqachon ko'rib chiqilgan.", show_alert=True)
        return

    await callback.message.edit_caption(
        caption=(callback.message.caption or "") + "\n\n❌ RAD ETILDI"
    )
    await callback.answer("Rad etildi")

    try:
        await callback.bot.send_message(
            result["user_id"],
            "❌ To'lovingiz tasdiqlanmadi. Agar bu xato deb hisoblasangiz, admin bilan bog'laning.",
        )
    except Exception:
        pass


# ---------------- Skin qo'shish ----------------

class AddSkinState(StatesGroup):
    name = State()
    quality = State()
    price = State()
    asset_id = State()
    stock = State()


@router.callback_query(F.data == "admin_add_skin")
async def add_skin_start(callback: CallbackQuery, state: FSMContext):
    await callback.message.answer("Skin nomini kiriting (masalan: AK-47 | Jgучая ярость):", reply_markup=cancel_keyboard)
    await state.set_state(AddSkinState.name)
    await callback.answer()


@router.message(AddSkinState.name)
async def add_skin_name(message: Message, state: FSMContext):
    await state.update_data(name=message.text.strip())
    await message.answer("Sifatini kiriting (masalan: Закалённое в боях):", reply_markup=cancel_keyboard)
    await state.set_state(AddSkinState.quality)


@router.message(AddSkinState.quality)
async def add_skin_quality(message: Message, state: FSMContext):
    await state.update_data(quality=message.text.strip())
    await message.answer("Narxini tanga bilan kiriting (masalan: 500):", reply_markup=cancel_keyboard)
    await state.set_state(AddSkinState.price)


@router.message(AddSkinState.price)
async def add_skin_price(message: Message, state: FSMContext):
    if not message.text.strip().isdigit():
        await message.answer("❌ Faqat raqam kiriting.", reply_markup=cancel_keyboard)
        return
    await state.update_data(price=int(message.text.strip()))
    await message.answer(
        "Steam bank akkauntdagi item asset_id'sini kiriting\n"
        "(inventar sahifasi manba kodidan yoki Steam Web API orqali topiladi):",
        reply_markup=cancel_keyboard,
    )
    await state.set_state(AddSkinState.asset_id)


@router.message(AddSkinState.asset_id)
async def add_skin_asset(message: Message, state: FSMContext):
    await state.update_data(asset_id=message.text.strip())
    await message.answer("Nechta dona bor? (odatda 1):", reply_markup=cancel_keyboard)
    await state.set_state(AddSkinState.stock)


@router.message(AddSkinState.stock)
async def add_skin_stock(message: Message, state: FSMContext):
    if not message.text.strip().isdigit():
        await message.answer("❌ Faqat raqam kiriting.", reply_markup=cancel_keyboard)
        return
    data = await state.get_data()
    stock = int(message.text.strip())

    await db.add_skin(
        name=data["name"],
        quality=data["quality"],
        price=data["price"],
        steam_asset_id=data["asset_id"],
        stock=stock,
    )
    await state.clear()
    await message.answer(
        f"✅ Skin qo'shildi:\n{data['name']} — {data['price']} tanga, {stock} dona",
        reply_markup=main_menu,
    )


# ---------------- Vazifa qo'shish ----------------

class AddTaskState(StatesGroup):
    title = State()
    description = State()
    reward = State()
    task_type = State()
    target = State()


@router.callback_query(F.data == "admin_add_task")
async def add_task_start(callback: CallbackQuery, state: FSMContext):
    await callback.message.answer("Vazifa nomini kiriting:", reply_markup=cancel_keyboard)
    await state.set_state(AddTaskState.title)
    await callback.answer()


@router.message(AddTaskState.title)
async def add_task_title(message: Message, state: FSMContext):
    await state.update_data(title=message.text.strip())
    await message.answer("Qisqacha tavsif yozing:", reply_markup=cancel_keyboard)
    await state.set_state(AddTaskState.description)


@router.message(AddTaskState.description)
async def add_task_description(message: Message, state: FSMContext):
    await state.update_data(description=message.text.strip())
    await message.answer("Mukofot miqdorini kiriting (tanga):", reply_markup=cancel_keyboard)
    await state.set_state(AddTaskState.reward)


@router.message(AddTaskState.reward)
async def add_task_reward(message: Message, state: FSMContext):
    if not message.text.strip().isdigit():
        await message.answer("❌ Faqat raqam kiriting.", reply_markup=cancel_keyboard)
        return
    await state.update_data(reward=int(message.text.strip()))
    await message.answer("Vazifa turini tanlang:", reply_markup=task_type_keyboard)
    await state.set_state(AddTaskState.task_type)


@router.callback_query(AddTaskState.task_type, F.data.startswith("tasktype:"))
async def add_task_type(callback: CallbackQuery, state: FSMContext):
    task_type = callback.data.split(":")[1]
    await state.update_data(task_type=task_type)

    if task_type == "channel_subscribe":
        await callback.message.answer("Kanal username'ini kiriting (masalan @csthx):", reply_markup=cancel_keyboard)
        await state.set_state(AddTaskState.target)
    else:
        data = await state.get_data()
        await db.add_task(data["title"], data["description"], data["reward"], task_type, None)
        await state.clear()
        await callback.message.answer(f"✅ Vazifa qo'shildi: {data['title']}", reply_markup=main_menu)
    await callback.answer()


@router.message(AddTaskState.target)
async def add_task_target(message: Message, state: FSMContext):
    data = await state.get_data()
    target = message.text.strip()
    await db.add_task(data["title"], data["description"], data["reward"], data["task_type"], target)
    await state.clear()
    await message.answer(f"✅ Vazifa qo'shildi: {data['title']}", reply_markup=main_menu)


# ---------------- Promokod yaratish ----------------

class AddPromoState(StatesGroup):
    code = State()
    reward = State()
    max_uses = State()


@router.callback_query(F.data == "admin_add_promo")
async def add_promo_start(callback: CallbackQuery, state: FSMContext):
    await callback.message.answer(
        "Promokod matnini kiriting (masalan: CSTHX100):", reply_markup=cancel_keyboard
    )
    await state.set_state(AddPromoState.code)
    await callback.answer()


@router.message(AddPromoState.code)
async def add_promo_code(message: Message, state: FSMContext):
    await state.update_data(code=message.text.strip().upper())
    await message.answer("Har bir ishlatgan odamga qancha tanga berilsin?", reply_markup=cancel_keyboard)
    await state.set_state(AddPromoState.reward)


@router.message(AddPromoState.reward)
async def add_promo_reward(message: Message, state: FSMContext):
    if not message.text.strip().isdigit():
        await message.answer("❌ Faqat raqam kiriting.", reply_markup=cancel_keyboard)
        return
    await state.update_data(reward=int(message.text.strip()))
    await message.answer("Nechta kishi ishlata olsin? (masalan: 100):", reply_markup=cancel_keyboard)
    await state.set_state(AddPromoState.max_uses)


@router.message(AddPromoState.max_uses)
async def add_promo_max_uses(message: Message, state: FSMContext):
    if not message.text.strip().isdigit():
        await message.answer("❌ Faqat raqam kiriting.", reply_markup=cancel_keyboard)
        return

    data = await state.get_data()
    max_uses = int(message.text.strip())
    created = await db.create_promo_code(data["code"], data["reward"], max_uses)
    await state.clear()

    if created:
        await message.answer(
            f"✅ Promokod yaratildi!\n\n"
            f"Kod: {data['code']}\n"
            f"Mukofot: {data['reward']} tanga\n"
            f"Limit: {max_uses} kishi\n\n"
            f"Foydalanuvchilarga shu kodni tarqating — ular Profil → 🎁 Promokod orqali kirita oladi.",
            reply_markup=main_menu,
        )
    else:
        await message.answer(f"❌ '{data['code']}' kodi allaqachon mavjud, boshqa nom tanlang.", reply_markup=main_menu)


# ---------------- Balans boshqarish ----------------

class BalanceState(StatesGroup):
    query = State()      # foydalanuvchini topish (ID yoki @username)
    action = State()     # qo'shish yoki ayirish
    amount = State()     # miqdor


@router.callback_query(F.data == "admin_balance")
async def balance_start(callback: CallbackQuery, state: FSMContext):
    await callback.message.answer(
        "Foydalanuvchining Telegram ID'sini yoki @username'ini kiriting:",
        reply_markup=cancel_keyboard,
    )
    await state.set_state(BalanceState.query)
    await callback.answer()


@router.message(BalanceState.query)
async def balance_find_user(message: Message, state: FSMContext):
    user = await db.find_user(message.text)
    if not user:
        await message.answer(
            "❌ Foydalanuvchi topilmadi. Qaytadan kiriting (ID yoki @username):",
            reply_markup=cancel_keyboard,
        )
        return

    await state.update_data(target_id=user["telegram_id"])
    username = f"@{user['username']}" if user["username"] else "—"
    await message.answer(
        f"👤 Foydalanuvchi topildi:\n"
        f"ID: {user['telegram_id']}\n"
        f"Username: {username}\n"
        f"💰 Balans: {user['balance']} tanga\n\n"
        f"Nima qilamiz?",
        reply_markup=balance_action_keyboard(),
    )
    await state.set_state(BalanceState.action)


@router.callback_query(BalanceState.action, F.data.in_({"balance_add", "balance_sub"}))
async def balance_choose_action(callback: CallbackQuery, state: FSMContext):
    action = "add" if callback.data == "balance_add" else "sub"
    await state.update_data(action=action)
    verb = "qo'shiladigan" if action == "add" else "ayiriladigan"
    await callback.message.answer(f"{verb.capitalize()} miqdorni kiriting (tanga):", reply_markup=cancel_keyboard)
    await state.set_state(BalanceState.amount)
    await callback.answer()


@router.message(BalanceState.amount)
async def balance_apply(message: Message, state: FSMContext):
    if not message.text.strip().isdigit() or int(message.text.strip()) <= 0:
        await message.answer("❌ Faqat musbat raqam kiriting.", reply_markup=cancel_keyboard)
        return

    data = await state.get_data()
    amount = int(message.text.strip())
    target_id = data["target_id"]

    user = await db.get_user(target_id)
    if not user:
        await state.clear()
        await message.answer("❌ Foydalanuvchi topilmadi.", reply_markup=main_menu)
        return

    if data["action"] == "sub":
        # balans manfiy bo'lib ketmasin
        amount = min(amount, user["balance"])
        delta = -amount
    else:
        delta = amount

    await db.update_balance(target_id, delta)
    updated = await db.get_user(target_id)
    await state.clear()

    sign = "+" if delta >= 0 else ""
    await message.answer(
        f"✅ Bajarildi!\n"
        f"👤 {target_id} balansiga {sign}{delta} tanga.\n"
        f"💰 Yangi balans: {updated['balance']} tanga",
        reply_markup=main_menu,
    )

    try:
        if delta > 0:
            await message.bot.send_message(
                target_id, f"🎉 Balansingizga admin tomonidan {delta} tanga qo'shildi!"
            )
        elif delta < 0:
            await message.bot.send_message(
                target_id, f"ℹ️ Balansingizdan admin tomonidan {-delta} tanga ayirildi."
            )
    except Exception:
        pass  # foydalanuvchi botni bloklagan bo'lishi mumkin


# ---------------- Ban / Unban ----------------

class BanState(StatesGroup):
    query = State()
    action = State()


@router.callback_query(F.data == "admin_ban")
async def ban_start(callback: CallbackQuery, state: FSMContext):
    await callback.message.answer(
        "Foydalanuvchining Telegram ID'sini yoki @username'ini kiriting:",
        reply_markup=cancel_keyboard,
    )
    await state.set_state(BanState.query)
    await callback.answer()


@router.message(BanState.query)
async def ban_find_user(message: Message, state: FSMContext):
    user = await db.find_user(message.text)
    if not user:
        await message.answer(
            "❌ Foydalanuvchi topilmadi. Qaytadan kiriting (ID yoki @username):",
            reply_markup=cancel_keyboard,
        )
        return

    await state.update_data(target_id=user["telegram_id"])
    username = f"@{user['username']}" if user["username"] else "—"
    status = "🚫 BAN QILINGAN" if user["banned"] else "✅ Faol"
    await message.answer(
        f"👤 Foydalanuvchi:\n"
        f"ID: {user['telegram_id']}\n"
        f"Username: {username}\n"
        f"💰 Balans: {user['balance']} tanga\n"
        f"Holat: {status}",
        reply_markup=ban_action_keyboard(is_banned=bool(user["banned"])),
    )
    await state.set_state(BanState.action)


@router.callback_query(BanState.action, F.data.in_({"ban_ban", "ban_unban"}))
async def ban_apply(callback: CallbackQuery, state: FSMContext):
    data = await state.get_data()
    target_id = data["target_id"]
    ban = callback.data == "ban_ban"

    await db.set_banned(target_id, ban)
    await state.clear()

    if ban:
        await callback.message.answer(f"🚫 {target_id} ban qilindi.", reply_markup=main_menu)
    else:
        await callback.message.answer(f"✅ {target_id} ban'dan chiqarildi.", reply_markup=main_menu)
        try:
            await callback.bot.send_message(
                target_id, "✅ Sizga botdan foydalanish qayta ochildi."
            )
        except Exception:
            pass
    await callback.answer()


# ---------------- Random pool boshqaruvi ----------------

@router.callback_query(F.data == "admin_random_pool")
async def random_pool_open(callback: CallbackQuery):
    skins = await db.list_all_skins()
    if not skins:
        await callback.answer("Hozircha skinlar yo'q. Avval skin qo'shing.", show_alert=True)
        return

    pool_count = await db.count_random_pool()
    await callback.message.answer(
        f"🎲 Random pool boshqaruvi\n\n"
        f"✅ belgisi bor skinlar tasodifiy skin o'yinida qatnashadi.\n"
        f"Hozir pool'da: {pool_count} ta skin.\n"
        f"Skin ustiga bosib qo'shing yoki olib tashlang:",
        reply_markup=random_pool_keyboard(skins),
    )
    await callback.answer()


@router.callback_query(F.data.startswith("pool_toggle:"))
async def random_pool_toggle(callback: CallbackQuery):
    skin_id = int(callback.data.split(":")[1])
    skin = await db.get_skin(skin_id)
    if not skin:
        await callback.answer("Skin topilmadi.", show_alert=True)
        return

    new_state = not skin["in_random_pool"]
    await db.set_random_pool(skin_id, new_state)

    # ro'yxatni yangilangan holatda qayta chizamiz
    skins = await db.list_all_skins()
    try:
        await callback.message.edit_reply_markup(reply_markup=random_pool_keyboard(skins))
    except Exception:
        pass  # markup o'zgarmagan bo'lsa Telegram xato beradi — e'tiborsiz qoldiramiz

    if new_state:
        await callback.answer(f"✅ {skin['name']} pool'ga qo'shildi")
    else:
        await callback.answer(f"☑️ {skin['name']} pool'dan olib tashlandi")


@router.callback_query(F.data == "pool_close")
async def random_pool_close(callback: CallbackQuery):
    try:
        await callback.message.delete()
    except Exception:
        await callback.message.edit_reply_markup(reply_markup=None)
    await callback.answer("Yopildi")


# ---------------- To'lov paketlari boshqaruvi ----------------
# Admin panel orqali kodga tegmasdan paket narxlarini o'zgartirish mumkin.

class PackageState(StatesGroup):
    edit_values = State()   # mavjud paketni tahrirlash: "summa tanga"
    new_method = State()    # yangi paket: usul tanlash
    new_values = State()    # yangi paket: "summa tanga"


PKG_LIST_TEXT = (
    "📦 To'lov paketlari\n\n"
    "✅ — faol (foydalanuvchilarga ko'rinadi), 🚫 — o'chirilgan.\n"
    "Tahrirlash uchun paket ustiga bosing:"
)


async def _show_package_list(callback: CallbackQuery, *, edit: bool = False):
    packages = await db.list_all_payment_packages()
    kb = admin_packages_keyboard(packages)
    if edit:
        try:
            await callback.message.edit_text(PKG_LIST_TEXT, reply_markup=kb)
            return
        except Exception:
            pass  # matn o'zgarmagan bo'lsa Telegram xato beradi — yangi xabar yuboramiz
    await callback.message.answer(PKG_LIST_TEXT, reply_markup=kb)


@router.callback_query(F.data == "adm_pkg_list")
async def packages_open(callback: CallbackQuery, state: FSMContext):
    await state.clear()
    # Admin menyudan ochilsa yangi xabar, paket ichidan "Orqaga" bosilsa —
    # o'sha xabarni tahrirlaymiz. edit=True ikkala holatda ham to'g'ri ishlaydi:
    # tahrirlab bo'lmasa yangi xabar yuboriladi.
    await _show_package_list(callback, edit="Paket #" in (callback.message.text or ""))
    await callback.answer()


@router.callback_query(F.data == "adm_pkg_close")
async def packages_close(callback: CallbackQuery):
    try:
        await callback.message.delete()
    except Exception:
        await callback.message.edit_reply_markup(reply_markup=None)
    await callback.answer("Yopildi")


@router.callback_query(F.data.startswith("adm_pkg:"))
async def package_open(callback: CallbackQuery):
    package_id = int(callback.data.split(":")[1])
    p = await db.get_payment_package(package_id)
    if not p:
        await callback.answer("Paket topilmadi.", show_alert=True)
        return

    unit = "so'm" if p["payment_method"] == "uzs" else "⭐"
    method_name = "💳 So'm (karta)" if p["payment_method"] == "uzs" else "⭐ Telegram Stars"
    status = "✅ Faol" if p["active"] else "🚫 O'chirilgan"
    await callback.message.edit_text(
        f"📦 Paket #{p['id']}\n\n"
        f"Usul: {method_name}\n"
        f"To'lov: {_fmt(p['amount'])} {unit}\n"
        f"Beriladigan tanga: {_fmt(p['coins'])}\n"
        f"Holat: {status}",
        reply_markup=admin_package_edit_keyboard(p["id"], bool(p["active"])),
    )
    await callback.answer()


@router.callback_query(F.data.startswith("adm_pkg_edit:"))
async def package_edit_start(callback: CallbackQuery, state: FSMContext):
    package_id = int(callback.data.split(":")[1])
    p = await db.get_payment_package(package_id)
    if not p:
        await callback.answer("Paket topilmadi.", show_alert=True)
        return

    unit = "so'm" if p["payment_method"] == "uzs" else "stars"
    await state.update_data(package_id=package_id)
    await state.set_state(PackageState.edit_values)
    await callback.message.answer(
        f"✏️ Yangi qiymatlarni bitta qatorda kiriting:\n\n"
        f"SUMMA TANGA\n\n"
        f"Masalan: 100000 80000\n"
        f"(ya'ni {unit}da to'lov miqdori, keyin beriladigan tanga)\n\n"
        f"Hozirgi qiymat: {_fmt(p['amount'])} {unit} → {_fmt(p['coins'])} tanga",
        reply_markup=cancel_keyboard,
    )
    await callback.answer()


def _parse_amount_coins(text: str) -> tuple[int, int] | None:
    """
    '100000 80000', '100 000 → 80 000' yoki '100000, 80000' ko'rinishidagi
    matndan ikkita musbat son ajratadi. Ajratuvchi (→, ->, ,) bo'lsa, har bir
    tomondagi probellar son ichidagi ming ajratkichi deb hisoblanadi.
    """
    text = (text or "").strip()
    for sep in ("→", "->", ","):
        if sep in text:
            left, _, right = text.partition(sep)
            a, c = left.replace(" ", ""), right.replace(" ", "")
            if a.isdigit() and c.isdigit() and int(a) > 0 and int(c) > 0:
                return int(a), int(c)
            return None
    parts = text.split()
    if len(parts) == 2 and all(p.isdigit() for p in parts):
        amount, coins = int(parts[0]), int(parts[1])
        if amount > 0 and coins > 0:
            return amount, coins
    return None


@router.message(PackageState.edit_values)
async def package_edit_apply(message: Message, state: FSMContext):
    parsed = _parse_amount_coins(message.text or "")
    if not parsed:
        await message.answer(
            "❌ Noto'g'ri format. Ikkita musbat son kiriting, masalan: 100000 80000",
            reply_markup=cancel_keyboard,
        )
        return

    data = await state.get_data()
    amount, coins = parsed
    await db.update_payment_package(data["package_id"], amount, coins)
    await state.clear()
    await message.answer(
        f"✅ Paket yangilandi: {_fmt(amount)} → {_fmt(coins)} tanga",
        reply_markup=main_menu,
    )


@router.callback_query(F.data.startswith("adm_pkg_toggle:"))
async def package_toggle(callback: CallbackQuery):
    package_id = int(callback.data.split(":")[1])
    p = await db.get_payment_package(package_id)
    if not p:
        await callback.answer("Paket topilmadi.", show_alert=True)
        return

    new_active = await db.toggle_payment_package(package_id)
    await callback.answer("✅ Paket yoqildi" if new_active else "🚫 Paket o'chirildi (yashirildi)")

    p = await db.get_payment_package(package_id)
    unit = "so'm" if p["payment_method"] == "uzs" else "⭐"
    method_name = "💳 So'm (karta)" if p["payment_method"] == "uzs" else "⭐ Telegram Stars"
    status = "✅ Faol" if p["active"] else "🚫 O'chirilgan"
    try:
        await callback.message.edit_text(
            f"📦 Paket #{p['id']}\n\n"
            f"Usul: {method_name}\n"
            f"To'lov: {_fmt(p['amount'])} {unit}\n"
            f"Beriladigan tanga: {_fmt(p['coins'])}\n"
            f"Holat: {status}",
            reply_markup=admin_package_edit_keyboard(p["id"], bool(p["active"])),
        )
    except Exception:
        pass


@router.callback_query(F.data.startswith("adm_pkg_del:"))
async def package_delete(callback: CallbackQuery):
    package_id = int(callback.data.split(":")[1])
    await db.delete_payment_package(package_id)
    await callback.answer("🗑 Paket o'chirildi")
    await _show_package_list(callback, edit=True)


@router.callback_query(F.data == "adm_pkg_add")
async def package_add_start(callback: CallbackQuery, state: FSMContext):
    await state.set_state(PackageState.new_method)
    await callback.message.answer(
        "➕ Yangi paket. To'lov usulini tanlang:",
        reply_markup=admin_package_method_keyboard,
    )
    await callback.answer()


@router.callback_query(PackageState.new_method, F.data.startswith("adm_pkg_method:"))
async def package_add_method(callback: CallbackQuery, state: FSMContext):
    method = callback.data.split(":")[1]  # 'uzs' | 'stars'
    await state.update_data(method=method)
    await state.set_state(PackageState.new_values)

    unit = "so'm" if method == "uzs" else "stars"
    await callback.message.answer(
        f"Qiymatlarni bitta qatorda kiriting:\n\n"
        f"SUMMA TANGA\n\n"
        f"Masalan: 100000 80000\n"
        f"(ya'ni {unit}da to'lov miqdori, keyin beriladigan tanga)",
        reply_markup=cancel_keyboard,
    )
    await callback.answer()


@router.message(PackageState.new_values)
async def package_add_apply(message: Message, state: FSMContext):
    parsed = _parse_amount_coins(message.text or "")
    if not parsed:
        await message.answer(
            "❌ Noto'g'ri format. Ikkita musbat son kiriting, masalan: 100000 80000",
            reply_markup=cancel_keyboard,
        )
        return

    data = await state.get_data()
    amount, coins = parsed
    await db.add_payment_package(data["method"], amount, coins)
    await state.clear()

    unit = "so'm" if data["method"] == "uzs" else "⭐"
    await message.answer(
        f"✅ Yangi paket qo'shildi: {_fmt(amount)} {unit} → {_fmt(coins)} tanga",
        reply_markup=main_menu,
    )


# ---------------- Stars refund ----------------
# Telegram Stars to'lovini qaytarish: berilgan tanga balansdan ayiriladi va
# stars foydalanuvchiga Telegram API (refund_star_payment) orqali qaytariladi.

class StarsRefundState(StatesGroup):
    topup_id = State()


@router.callback_query(F.data == "admin_stars_refund")
async def stars_refund_start(callback: CallbackQuery, state: FSMContext):
    await state.set_state(StarsRefundState.topup_id)
    await callback.message.answer(
        "↩️ Stars refund\n\n"
        "Qaytarilishi kerak bo'lgan to'lov raqamini (#ID) kiriting.\n"
        "ID Stars to'lovi kelganda adminlarga yuborilgan xabarda ko'rsatilgan:",
        reply_markup=cancel_keyboard,
    )
    await callback.answer()


@router.message(StarsRefundState.topup_id)
async def stars_refund_find(message: Message, state: FSMContext):
    raw = (message.text or "").strip().lstrip("#")
    if not raw.isdigit():
        await message.answer("❌ Faqat to'lov raqamini kiriting (masalan: 12 yoki #12).", reply_markup=cancel_keyboard)
        return

    topup_id = int(raw)
    topup = await db.get_topup(topup_id)
    if not topup or topup["payment_method"] != "stars":
        await message.answer("❌ Bunday Stars to'lovi topilmadi. Qaytadan kiriting:", reply_markup=cancel_keyboard)
        return
    if topup["status"] == "refunded":
        await state.clear()
        await message.answer("ℹ️ Bu to'lov allaqachon qaytarilgan.", reply_markup=main_menu)
        return
    if topup["status"] != "paid" or not topup["telegram_charge_id"]:
        await state.clear()
        await message.answer("❌ Bu to'lov yakunlanmagan — qaytarib bo'lmaydi.", reply_markup=main_menu)
        return

    await state.clear()
    await message.answer(
        f"↩️ Refund tasdiqlash\n\n"
        f"To'lov: #{topup['id']}\n"
        f"Foydalanuvchi ID: {topup['user_id']}\n"
        f"⭐ Qaytariladi: {_fmt(topup['amount'])} stars\n"
        f"💰 Balansdan ayiriladi: {_fmt(topup['coins'])} tanga\n\n"
        f"Davom etamizmi?",
        reply_markup=stars_refund_keyboard(topup["id"]),
    )


@router.callback_query(F.data.startswith("stars_refund_yes:"))
async def stars_refund_apply(callback: CallbackQuery):
    topup_id = int(callback.data.split(":")[1])

    # avval Telegram orqali stars'ni qaytarishga urinamiz — muvaffaqiyatli
    # bo'lsagina bazadagi holatni o'zgartiramiz (aks holda holat buzilib qoladi)
    topup = await db.get_topup(topup_id)
    if not topup or topup["payment_method"] != "stars" or topup["status"] != "paid":
        await callback.answer("Bu to'lovni qaytarib bo'lmaydi.", show_alert=True)
        return

    try:
        await callback.bot.refund_star_payment(
            user_id=topup["user_id"],
            telegram_payment_charge_id=topup["telegram_charge_id"],
        )
    except Exception as e:
        await callback.answer(f"❌ Telegram refund xatosi: {e}", show_alert=True)
        return

    result = await db.refund_stars_topup(topup_id)
    if not result:
        # Telegram qaytardi, lekin baza yangilanmadi (juda kam uchraydigan holat) —
        # adminga aniq xabar beramiz
        await callback.message.answer(
            f"⚠️ Stars Telegram orqali qaytarildi, lekin #{topup_id} holatini yangilab bo'lmadi. "
            f"Balansni qo'lda tekshiring."
        )
        await callback.answer()
        return

    await callback.message.edit_text(
        f"✅ Refund bajarildi!\n\n"
        f"To'lov: #{topup_id}\n"
        f"⭐ Qaytarildi: {_fmt(result['amount'])} stars\n"
        f"💰 Balansdan ayirildi: {_fmt(result['coins'])} tanga"
    )
    await callback.answer("Refund bajarildi ✅")

    try:
        await callback.bot.send_message(
            result["user_id"],
            f"↩️ Stars to'lovingiz (#{topup_id}) qaytarildi.\n"
            f"⭐ {_fmt(result['amount'])} stars hisobingizga qaytadi.\n"
            f"💰 {_fmt(result['coins'])} tanga balansingizdan ayirildi.",
        )
    except Exception:
        pass
