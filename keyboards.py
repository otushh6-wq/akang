from aiogram.types import (
    ReplyKeyboardMarkup,
    KeyboardButton,
    InlineKeyboardMarkup,
    InlineKeyboardButton,
)

main_menu = ReplyKeyboardMarkup(
    keyboard=[
        [KeyboardButton(text="📋 Vazifalar"), KeyboardButton(text="🛒 Do'kon")],
        [KeyboardButton(text="🎁 Kunlik bonus"), KeyboardButton(text="🎲 Tasodifiy skin")],
        [KeyboardButton(text="🤝 Referal"), KeyboardButton(text="👤 Profil")],
        [KeyboardButton(text="📦 Buyurtmalarim"), KeyboardButton(text="🏆 Reyting")],
        [KeyboardButton(text="💳 Hisob to'ldirish")],
    ],
    resize_keyboard=True,
)


def subscription_keyboard(channel: str) -> InlineKeyboardMarkup:
    """Majburiy obuna: kanalga o'tish + tekshirish tugmalari."""
    channel_link = f"https://t.me/{channel.lstrip('@')}"
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="📢 Kanalga o'tish", url=channel_link)],
            [InlineKeyboardButton(text="✅ Tekshirish", callback_data="check_subscription")],
        ]
    )


def task_keyboard(task_id: int) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="✅ Bajarildi", callback_data=f"task_check:{task_id}")]
        ]
    )


def shop_keyboard(skin_id: int, offset: int, total: int, filter_active: bool = False) -> InlineKeyboardMarkup:
    filter_text = "🔍 Filtr ✅" if filter_active else "🔍 Filtr"
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text="⬅️", callback_data=f"shop_nav:{offset-1}"),
                InlineKeyboardButton(text=f"{offset+1}/{total}", callback_data="noop"),
                InlineKeyboardButton(text="➡️", callback_data=f"shop_nav:{offset+1}"),
            ],
            [InlineKeyboardButton(text=filter_text, callback_data="shop_filter")],
            [InlineKeyboardButton(text="💰 Sotib olish", callback_data=f"buy:{skin_id}")],
        ]
    )


def shop_filter_keyboard(categories: list[str], selected: set[str]) -> InlineKeyboardMarkup:
    """
    Kategoriya filtri: tanlanganlar yonida ✅ chiqadi.
    Kategoriyalar 2 ustunli qilib joylashtiriladi — ro'yxat ixcham bo'lsin uchun.
    callback_data'da kategoriya NOMI emas, INDEKSI yuboriladi — Telegram'da
    callback_data 64 bayt bilan cheklangan, uzun kirillcha nomlar sig'masligi mumkin.
    """
    rows = []
    row = []
    for i, cat in enumerate(categories):
        mark = "✅ " if cat in selected else ""
        row.append(InlineKeyboardButton(text=f"{mark}{cat}", callback_data=f"filter_toggle:{i}"))
        if len(row) == 2:
            rows.append(row)
            row = []
    if row:
        rows.append(row)

    rows.append([
        InlineKeyboardButton(text="🗑 Tozalash", callback_data="filter_clear"),
        InlineKeyboardButton(text="✅ Ko'rsatish", callback_data="filter_apply"),
    ])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def confirm_purchase_keyboard(skin_id: int) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text="✅ Ha, sotib olaman", callback_data=f"buy_confirm:{skin_id}"),
                InlineKeyboardButton(text="❌ Bekor qilish", callback_data="buy_cancel"),
            ]
        ]
    )


profile_menu = InlineKeyboardMarkup(
    inline_keyboard=[
        [
            InlineKeyboardButton(text="🔗 Trade-URL", callback_data="open_tradeurl"),
            InlineKeyboardButton(text="🎁 Promokod", callback_data="open_promo"),
        ]
    ]
)

admin_menu = InlineKeyboardMarkup(
    inline_keyboard=[
        [InlineKeyboardButton(text="➕ Skin qo'shish", callback_data="admin_add_skin")],
        [InlineKeyboardButton(text="➕ Vazifa qo'shish", callback_data="admin_add_task")],
        [InlineKeyboardButton(text="🎁 Promokod yaratish", callback_data="admin_add_promo")],
        [InlineKeyboardButton(text="💰 Balans boshqarish", callback_data="admin_balance")],
        [InlineKeyboardButton(text="📦 To'lov paketlari", callback_data="adm_pkg_list")],
        [InlineKeyboardButton(text="↩️ Stars refund", callback_data="admin_stars_refund")],
        [InlineKeyboardButton(text="🚫 Ban / Unban", callback_data="admin_ban")],
        [InlineKeyboardButton(text="🎲 Random pool boshqarish", callback_data="admin_random_pool")],
        [InlineKeyboardButton(text="📊 Statistika", callback_data="admin_stats")],
    ]
)


def random_pool_keyboard(skins: list[dict]) -> InlineKeyboardMarkup:
    """
    Admin uchun: har bir skin yonida uni random pool'ga qo'shish/olib tashlash tugmasi.
    Faqat shu ro'yxatda ✅ belgilangan skinlar tasodifiy skin o'yinida chiqadi.
    """
    rows = []
    for s in skins:
        mark = "✅" if s["in_random_pool"] else "☑️"
        rows.append([
            InlineKeyboardButton(
                text=f"{mark} {s['name']} — {s['price']} tanga",
                callback_data=f"pool_toggle:{s['id']}",
            )
        ])
    rows.append([InlineKeyboardButton(text="❌ Yopish", callback_data="pool_close")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


random_skin_confirm = InlineKeyboardMarkup(
    inline_keyboard=[
        [
            InlineKeyboardButton(text="🎲 Ha, omadimni sinayman", callback_data="random_confirm"),
            InlineKeyboardButton(text="❌ Bekor qilish", callback_data="random_cancel"),
        ]
    ]
)


def balance_action_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text="➕ Qo'shish", callback_data="balance_add"),
                InlineKeyboardButton(text="➖ Ayirish", callback_data="balance_sub"),
            ],
            [InlineKeyboardButton(text="❌ Bekor qilish", callback_data="admin_cancel")],
        ]
    )


def ban_action_keyboard(is_banned: bool) -> InlineKeyboardMarkup:
    if is_banned:
        action_btn = InlineKeyboardButton(text="✅ Ban'dan chiqarish", callback_data="ban_unban")
    else:
        action_btn = InlineKeyboardButton(text="🚫 Ban qilish", callback_data="ban_ban")
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [action_btn],
            [InlineKeyboardButton(text="❌ Bekor qilish", callback_data="admin_cancel")],
        ]
    )

cancel_keyboard = InlineKeyboardMarkup(
    inline_keyboard=[[InlineKeyboardButton(text="❌ Bekor qilish", callback_data="admin_cancel")]]
)

task_type_keyboard = InlineKeyboardMarkup(
    inline_keyboard=[
        [InlineKeyboardButton(text="Kanalga obuna", callback_data="tasktype:channel_subscribe")],
        [InlineKeyboardButton(text="Boshqa (qo'lda tasdiqlash)", callback_data="tasktype:manual")],
    ]
)


def _fmt_num(n: int) -> str:
    """1000000 -> '1 000 000' — o'qish oson bo'lishi uchun."""
    return f"{n:,}".replace(",", " ")


payment_method_keyboard = InlineKeyboardMarkup(
    inline_keyboard=[
        [InlineKeyboardButton(text="💳 So'm (karta orqali)", callback_data="paymethod:uzs")],
        [InlineKeyboardButton(text="⭐ Telegram Stars", callback_data="paymethod:stars")],
        [InlineKeyboardButton(text="❌ Bekor qilish", callback_data="paymethod:cancel")],
    ]
)


def packages_keyboard(packages: list[dict], payment_method: str) -> InlineKeyboardMarkup:
    """
    Paket tanlash tugmalari. Har bir tugmada: to'lov miqdori -> beriladigan tanga.
    callback_data'da paket ID'si yuboriladi — narxlar bazadan olinadi,
    foydalanuvchi hech qachon o'z narxini o'zi belgilay olmaydi.
    """
    unit = "so'm" if payment_method == "uzs" else "⭐"
    rows = []
    for p in packages:
        rows.append([
            InlineKeyboardButton(
                text=f"{_fmt_num(p['amount'])} {unit} → {_fmt_num(p['coins'])} tanga",
                callback_data=f"pkg:{p['id']}",
            )
        ])
    rows.append([InlineKeyboardButton(text="⬅️ Orqaga", callback_data="pkg_back")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def admin_packages_keyboard(packages: list[dict]) -> InlineKeyboardMarkup:
    """
    Admin uchun paketlar ro'yxati. Har paket ustiga bosilsa tahrirlash menyusi ochiladi.
    """
    rows = []
    for p in packages:
        unit = "so'm" if p["payment_method"] == "uzs" else "⭐"
        mark = "✅" if p["active"] else "🚫"
        rows.append([
            InlineKeyboardButton(
                text=f"{mark} {_fmt_num(p['amount'])} {unit} → {_fmt_num(p['coins'])} tanga",
                callback_data=f"adm_pkg:{p['id']}",
            )
        ])
    rows.append([
        InlineKeyboardButton(text="➕ Yangi paket", callback_data="adm_pkg_add"),
        InlineKeyboardButton(text="❌ Yopish", callback_data="adm_pkg_close"),
    ])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def admin_package_edit_keyboard(package_id: int, active: bool) -> InlineKeyboardMarkup:
    toggle_text = "🚫 O'chirish (yashirish)" if active else "✅ Yoqish"
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="✏️ Narxni o'zgartirish", callback_data=f"adm_pkg_edit:{package_id}")],
            [InlineKeyboardButton(text=toggle_text, callback_data=f"adm_pkg_toggle:{package_id}")],
            [InlineKeyboardButton(text="🗑 Butunlay o'chirish", callback_data=f"adm_pkg_del:{package_id}")],
            [InlineKeyboardButton(text="⬅️ Orqaga", callback_data="adm_pkg_list")],
        ]
    )


admin_package_method_keyboard = InlineKeyboardMarkup(
    inline_keyboard=[
        [InlineKeyboardButton(text="💳 So'm", callback_data="adm_pkg_method:uzs")],
        [InlineKeyboardButton(text="⭐ Stars", callback_data="adm_pkg_method:stars")],
        [InlineKeyboardButton(text="❌ Bekor qilish", callback_data="admin_cancel")],
    ]
)


def stars_refund_keyboard(topup_id: int) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text="↩️ Ha, qaytarish", callback_data=f"stars_refund_yes:{topup_id}"),
                InlineKeyboardButton(text="❌ Bekor qilish", callback_data="admin_cancel"),
            ]
        ]
    )


def topup_confirm_keyboard(topup_id: int) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="✅ To'lov qildim", callback_data=f"topup_confirm:{topup_id}")],
            [InlineKeyboardButton(text="❌ Bekor qilish", callback_data=f"topup_cancel:{topup_id}")],
        ]
    )


def topup_admin_review_keyboard(topup_id: int) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text="✅ Tasdiqlash", callback_data=f"topup_approve:{topup_id}"),
                InlineKeyboardButton(text="❌ Rad etish", callback_data=f"topup_reject:{topup_id}"),
            ]
        ]
    )
