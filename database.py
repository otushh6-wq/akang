"""
SQLite ustida ishlovchi juda oddiy ORM'siz qatlam.
Kichik/o'rta bot uchun SQLite yetarli va bepul — alohida DB serveriga ehtiyoj yo'q.
Loyiha kattalashsa PostgreSQL'ga o'tish uchun faqat shu faylni o'zgartirish kifoya.
"""
import aiosqlite
import base64
import random
import time
from config import config


SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    telegram_id INTEGER UNIQUE NOT NULL,
    username TEXT,
    balance INTEGER NOT NULL DEFAULT 0,
    trade_url TEXT,
    referrer_id INTEGER,
    referral_bonus_unlocked INTEGER NOT NULL DEFAULT 0,
    banned INTEGER NOT NULL DEFAULT 0,
    last_daily_bonus INTEGER NOT NULL DEFAULT 0,
    created_at INTEGER NOT NULL
);

CREATE TABLE IF NOT EXISTS tasks (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL,
    description TEXT,
    reward INTEGER NOT NULL,
    task_type TEXT NOT NULL,       -- 'channel_subscribe' | 'manual'
    target TEXT,                   -- masalan @csthx (kanal username)
    active INTEGER NOT NULL DEFAULT 1
);

CREATE TABLE IF NOT EXISTS user_tasks (
    user_id INTEGER NOT NULL,
    task_id INTEGER NOT NULL,
    completed_at INTEGER NOT NULL,
    PRIMARY KEY (user_id, task_id)
);

CREATE TABLE IF NOT EXISTS skins (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    quality TEXT,
    price INTEGER NOT NULL,
    image_url TEXT,
    steam_asset_id TEXT NOT NULL,   -- bank akkauntdagi item asset id
    stock INTEGER NOT NULL DEFAULT 1,
    active INTEGER NOT NULL DEFAULT 1,
    in_random_pool INTEGER NOT NULL DEFAULT 0
);

CREATE TABLE IF NOT EXISTS orders (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    skin_id INTEGER NOT NULL,
    price INTEGER NOT NULL,
    status TEXT NOT NULL DEFAULT 'pending',  -- pending | sent | failed | refunded
    trade_offer_id TEXT,
    source TEXT NOT NULL DEFAULT 'shop',     -- 'shop' | 'random'
    created_at INTEGER NOT NULL
);

CREATE TABLE IF NOT EXISTS topups (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    amount INTEGER NOT NULL,          -- foydalanuvchi to'lagan summa (so'm yoki stars)
    unique_amount INTEGER NOT NULL,   -- kartaga aynan shuncha yuborilishi kerak (bank tarixida ajratish uchun); stars uchun 0
    screenshot_file_id TEXT,
    status TEXT NOT NULL DEFAULT 'pending',  -- pending | waiting_review | paid | rejected | refunded
    payment_method TEXT NOT NULL DEFAULT 'uzs',  -- 'uzs' | 'stars'
    coins INTEGER NOT NULL DEFAULT 0,            -- tasdiqlanganda balansga qo'shiladigan tanga
    telegram_charge_id TEXT,                     -- Stars to'lovi uchun (refund qilishda kerak)
    created_at INTEGER NOT NULL
);

CREATE TABLE IF NOT EXISTS payment_packages (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    payment_method TEXT NOT NULL,   -- 'uzs' | 'stars'
    amount INTEGER NOT NULL,        -- so'm yoki stars miqdori
    coins INTEGER NOT NULL,         -- shu paket uchun beriladigan tanga
    active INTEGER NOT NULL DEFAULT 1,
    sort_order INTEGER NOT NULL DEFAULT 0
);

CREATE TABLE IF NOT EXISTS promo_codes (
    code TEXT PRIMARY KEY,
    reward INTEGER NOT NULL,
    max_uses INTEGER NOT NULL,
    used_count INTEGER NOT NULL DEFAULT 0,
    active INTEGER NOT NULL DEFAULT 1,
    created_at INTEGER NOT NULL
);

CREATE TABLE IF NOT EXISTS promo_redemptions (
    user_id INTEGER NOT NULL,
    code TEXT NOT NULL,
    redeemed_at INTEGER NOT NULL,
    PRIMARY KEY (user_id, code)
);
"""


# Eski bazalarga yangi ustunlar qo'shish uchun migratsiyalar.
# Ustun allaqachon mavjud bo'lsa, ALTER TABLE xato beradi — biz uni e'tiborsiz qoldiramiz.
MIGRATIONS = [
    "ALTER TABLE users ADD COLUMN banned INTEGER NOT NULL DEFAULT 0",
    "ALTER TABLE users ADD COLUMN last_daily_bonus INTEGER NOT NULL DEFAULT 0",
    "ALTER TABLE skins ADD COLUMN in_random_pool INTEGER NOT NULL DEFAULT 0",
    "ALTER TABLE orders ADD COLUMN source TEXT NOT NULL DEFAULT 'shop'",
    "ALTER TABLE topups ADD COLUMN payment_method TEXT NOT NULL DEFAULT 'uzs'",
    "ALTER TABLE topups ADD COLUMN coins INTEGER NOT NULL DEFAULT 0",
    "ALTER TABLE topups ADD COLUMN telegram_charge_id TEXT",
]


# Boshlang'ich paketlar (foydalanuvchi bergan jadval asosida).
# Bular faqat payment_packages jadvali BO'SH bo'lganda bir marta yoziladi —
# keyin admin panel orqali kodga tegmasdan o'zgartirish mumkin.
DEFAULT_PACKAGES = [
    # (payment_method, amount, coins)
    ("uzs", 10_000, 8_000),
    ("uzs", 25_000, 20_000),
    ("uzs", 50_000, 40_000),
    ("uzs", 100_000, 80_000),
    ("uzs", 250_000, 210_000),      # +5% bonus
    ("uzs", 500_000, 430_000),      # +7.5% bonus
    ("uzs", 1_000_000, 900_000),    # +12.5% bonus
    ("stars", 50, 4_200),
    ("stars", 100, 8_500),
    ("stars", 250, 21_500),
    ("stars", 500, 43_500),
    ("stars", 1_000, 88_000),
    ("stars", 2_500, 225_000),
]


async def init_db():
    async with aiosqlite.connect(config.db_path) as db:
        await db.executescript(SCHEMA)
        for migration in MIGRATIONS:
            try:
                await db.execute(migration)
            except aiosqlite.OperationalError:
                pass  # ustun allaqachon mavjud

        # paketlar jadvali bo'sh bo'lsa — boshlang'ich narxlarni yozamiz
        cur = await db.execute("SELECT COUNT(*) FROM payment_packages")
        (pkg_count,) = await cur.fetchone()
        if pkg_count == 0:
            for i, (method, amount, coins) in enumerate(DEFAULT_PACKAGES):
                await db.execute(
                    "INSERT INTO payment_packages (payment_method, amount, coins, active, sort_order) "
                    "VALUES (?, ?, ?, 1, ?)",
                    (method, amount, coins, i),
                )

        await db.commit()


# ---------- foydalanuvchilar ----------

async def get_or_create_user(telegram_id: int, username: str | None, referrer_code: str | None) -> dict:
    async with aiosqlite.connect(config.db_path) as db:
        db.row_factory = aiosqlite.Row
        cur = await db.execute("SELECT * FROM users WHERE telegram_id = ?", (telegram_id,))
        row = await cur.fetchone()
        if row:
            return dict(row)

        referrer_id = decode_referral_code(referrer_code) if referrer_code else None
        # o'zini-o'zi referal qilib olmasin
        if referrer_id == telegram_id:
            referrer_id = None

        await db.execute(
            "INSERT INTO users (telegram_id, username, balance, referrer_id, created_at) VALUES (?, ?, 0, ?, ?)",
            (telegram_id, username, referrer_id, int(time.time())),
        )
        await db.commit()
        cur = await db.execute("SELECT * FROM users WHERE telegram_id = ?", (telegram_id,))
        row = await cur.fetchone()
        return dict(row)


async def get_user(telegram_id: int) -> dict | None:
    async with aiosqlite.connect(config.db_path) as db:
        db.row_factory = aiosqlite.Row
        cur = await db.execute("SELECT * FROM users WHERE telegram_id = ?", (telegram_id,))
        row = await cur.fetchone()
        return dict(row) if row else None


async def update_balance(telegram_id: int, delta: int):
    async with aiosqlite.connect(config.db_path) as db:
        await db.execute(
            "UPDATE users SET balance = balance + ? WHERE telegram_id = ?", (delta, telegram_id)
        )
        await db.commit()


async def set_trade_url(telegram_id: int, trade_url: str):
    async with aiosqlite.connect(config.db_path) as db:
        await db.execute(
            "UPDATE users SET trade_url = ? WHERE telegram_id = ?", (trade_url, telegram_id)
        )
        await db.commit()


def encode_referral_code(telegram_id: int) -> str:
    return base64.urlsafe_b64encode(str(telegram_id).encode()).decode().rstrip("=")


def decode_referral_code(code: str) -> int | None:
    try:
        padded = code + "=" * (-len(code) % 4)
        return int(base64.urlsafe_b64decode(padded).decode())
    except Exception:
        return None


async def count_referrals(telegram_id: int) -> int:
    async with aiosqlite.connect(config.db_path) as db:
        cur = await db.execute("SELECT COUNT(*) FROM users WHERE referrer_id = ?", (telegram_id,))
        (n,) = await cur.fetchone()
        return n


# ---------- vazifalar ----------

async def list_active_tasks() -> list[dict]:
    async with aiosqlite.connect(config.db_path) as db:
        db.row_factory = aiosqlite.Row
        cur = await db.execute("SELECT * FROM tasks WHERE active = 1")
        return [dict(r) for r in await cur.fetchall()]


async def is_task_completed(user_id: int, task_id: int) -> bool:
    async with aiosqlite.connect(config.db_path) as db:
        cur = await db.execute(
            "SELECT 1 FROM user_tasks WHERE user_id = ? AND task_id = ?", (user_id, task_id)
        )
        return (await cur.fetchone()) is not None


async def complete_task(user_id: int, task_id: int, reward: int):
    async with aiosqlite.connect(config.db_path) as db:
        await db.execute(
            "INSERT OR IGNORE INTO user_tasks (user_id, task_id, completed_at) VALUES (?, ?, ?)",
            (user_id, task_id, int(time.time())),
        )
        await db.execute(
            "UPDATE users SET balance = balance + ? WHERE telegram_id = ?", (reward, user_id)
        )
        await db.commit()


async def user_completed_any_task(telegram_id: int) -> bool:
    async with aiosqlite.connect(config.db_path) as db:
        cur = await db.execute("SELECT COUNT(*) FROM user_tasks WHERE user_id = ?", (telegram_id,))
        (n,) = await cur.fetchone()
        return n > 0


async def maybe_unlock_referral_bonus(telegram_id: int) -> int | None:
    """
    Foydalanuvchi kamida 1 ta vazifani bajarganda, agar u kimdir tomonidan
    taklif qilingan bo'lsa va bonus hali berilmagan bo'lsa — referrerga bonus beriladi.
    Qaytaradi: referrer_id (bonus berilgan bo'lsa) yoki None.
    """
    user = await get_user(telegram_id)
    if not user or not user["referrer_id"] or user["referral_bonus_unlocked"]:
        return None
    if not await user_completed_any_task(telegram_id):
        return None

    async with aiosqlite.connect(config.db_path) as db:
        await db.execute(
            "UPDATE users SET balance = balance + ? WHERE telegram_id = ?",
            (config.referral_bonus_referrer, user["referrer_id"]),
        )
        await db.execute(
            "UPDATE users SET balance = balance + ?, referral_bonus_unlocked = 1 WHERE telegram_id = ?",
            (config.referral_bonus_referred, telegram_id),
        )
        await db.commit()
    return user["referrer_id"]


# ---------- do'kon ----------

# Skin nomidan kategoriya (qurol turi) ajratib olish: "AK-47 | Neon Rider" -> "AK-47".
# SQLite ifodasi sifatida ham ishlatiladi, shuning uchun alohida saqlaymiz.
_CATEGORY_SQL = (
    "TRIM(CASE WHEN instr(name, '|') > 0 "
    "THEN substr(name, 1, instr(name, '|') - 1) ELSE name END)"
)


def skin_category(name: str) -> str:
    """Python tomonida ham xuddi shu qoida bilan kategoriya olamiz."""
    return name.split("|")[0].strip() if name else name


async def list_skin_categories() -> list[str]:
    """Do'kondagi barcha faol skinlarning kategoriyalari (alifbo tartibida)."""
    async with aiosqlite.connect(config.db_path) as db:
        cur = await db.execute(
            f"SELECT DISTINCT {_CATEGORY_SQL} AS cat FROM skins WHERE active = 1 ORDER BY cat"
        )
        rows = await cur.fetchall()
        return [r[0] for r in rows if r[0]]


async def list_skins(offset: int = 0, categories: list[str] | None = None) -> tuple[dict | None, int]:
    """
    Do'kon karuseli uchun bitta skin qaytaradi.
    categories berilsa — faqat shu kategoriyalarga mos skinlar hisoblanadi.
    """
    where = "active = 1"
    params: list = []
    if categories:
        placeholders = ",".join("?" for _ in categories)
        where += f" AND {_CATEGORY_SQL} IN ({placeholders})"
        params.extend(categories)

    async with aiosqlite.connect(config.db_path) as db:
        db.row_factory = aiosqlite.Row
        cur = await db.execute(f"SELECT COUNT(*) FROM skins WHERE {where}", params)
        (total,) = await cur.fetchone()
        if total == 0:
            return None, 0
        cur = await db.execute(
            f"SELECT * FROM skins WHERE {where} ORDER BY id LIMIT 1 OFFSET ?",
            (*params, offset % total),
        )
        row = await cur.fetchone()
        return (dict(row) if row else None), total


async def get_skin(skin_id: int) -> dict | None:
    async with aiosqlite.connect(config.db_path) as db:
        db.row_factory = aiosqlite.Row
        cur = await db.execute("SELECT * FROM skins WHERE id = ?", (skin_id,))
        row = await cur.fetchone()
        return dict(row) if row else None


async def try_charge_user(telegram_id: int, price: int) -> bool:
    """
    Balansdan pulni ATOMIK yechadi: faqat balans yetarli bo'lsa o'tadi.
    Ikki marta tez bosilganda balans minusga tushib ketmasligi uchun
    tekshiruv va yechish bitta so'rovda bajariladi.
    """
    async with aiosqlite.connect(config.db_path) as db:
        cur = await db.execute(
            "UPDATE users SET balance = balance - ? WHERE telegram_id = ? AND balance >= ?",
            (price, telegram_id, price),
        )
        await db.commit()
        return cur.rowcount > 0


async def try_decrement_stock(skin_id: int) -> bool:
    """
    Qoldiqni ATOMIK kamaytiradi: faqat stock > 0 bo'lsa o'tadi.
    Oxirgi donani ikki kishi bir vaqtda sotib ololmasligi uchun.
    """
    async with aiosqlite.connect(config.db_path) as db:
        cur = await db.execute(
            "UPDATE skins SET stock = stock - 1, "
            "active = CASE WHEN stock - 1 <= 0 THEN 0 ELSE active END "
            "WHERE id = ? AND stock > 0 AND active = 1",
            (skin_id,),
        )
        await db.commit()
        return cur.rowcount > 0


async def decrement_stock(skin_id: int):
    async with aiosqlite.connect(config.db_path) as db:
        await db.execute(
            "UPDATE skins SET stock = stock - 1, active = CASE WHEN stock - 1 <= 0 THEN 0 ELSE active END WHERE id = ?",
            (skin_id,),
        )
        await db.commit()


async def restock(skin_id: int):
    async with aiosqlite.connect(config.db_path) as db:
        await db.execute(
            "UPDATE skins SET stock = stock + 1, active = 1 WHERE id = ?", (skin_id,)
        )
        await db.commit()


async def create_order(user_id: int, skin_id: int, price: int, source: str = "shop") -> int:
    async with aiosqlite.connect(config.db_path) as db:
        cur = await db.execute(
            "INSERT INTO orders (user_id, skin_id, price, status, source, created_at) VALUES (?, ?, ?, 'pending', ?, ?)",
            (user_id, skin_id, price, source, int(time.time())),
        )
        await db.commit()
        return cur.lastrowid


async def update_order_status(order_id: int, status: str, trade_offer_id: str | None = None):
    async with aiosqlite.connect(config.db_path) as db:
        await db.execute(
            "UPDATE orders SET status = ?, trade_offer_id = ? WHERE id = ?",
            (status, trade_offer_id, order_id),
        )
        await db.commit()


async def get_order(order_id: int) -> dict | None:
    async with aiosqlite.connect(config.db_path) as db:
        db.row_factory = aiosqlite.Row
        cur = await db.execute("SELECT * FROM orders WHERE id = ?", (order_id,))
        row = await cur.fetchone()
        return dict(row) if row else None


# ---------- to'lov (balans to'ldirish) ----------

async def unique_amount_taken(unique_amount: int) -> bool:
    """Shu noyob summa hali yakunlanmagan boshqa to'lovda band emasligini tekshiradi."""
    async with aiosqlite.connect(config.db_path) as db:
        cur = await db.execute(
            "SELECT COUNT(*) FROM topups WHERE unique_amount = ? AND status IN ('pending', 'waiting_review')",
            (unique_amount,),
        )
        (count,) = await cur.fetchone()
        return count > 0


async def create_topup(user_id: int, amount: int, unique_amount: int, coins: int = 0) -> int:
    """Karta (so'm) orqali to'lov yozuvi. coins — tasdiqlanganda beriladigan tanga."""
    async with aiosqlite.connect(config.db_path) as db:
        cur = await db.execute(
            "INSERT INTO topups (user_id, amount, unique_amount, status, payment_method, coins, created_at) "
            "VALUES (?, ?, ?, 'pending', 'uzs', ?, ?)",
            (user_id, amount, unique_amount, coins, int(time.time())),
        )
        await db.commit()
        return cur.lastrowid


async def create_stars_topup(user_id: int, stars_amount: int, coins: int) -> int:
    """
    Telegram Stars to'lovi uchun 'pending' yozuv. Invoice yuborilganda yaratiladi,
    successful_payment kelganda 'paid' bo'ladi va balans to'ldiriladi.
    unique_amount stars uchun kerak emas — 0 yoziladi.
    """
    async with aiosqlite.connect(config.db_path) as db:
        cur = await db.execute(
            "INSERT INTO topups (user_id, amount, unique_amount, status, payment_method, coins, created_at) "
            "VALUES (?, ?, 0, 'pending', 'stars', ?, ?)",
            (user_id, stars_amount, coins, int(time.time())),
        )
        await db.commit()
        return cur.lastrowid


async def complete_stars_topup(topup_id: int, user_id: int, telegram_charge_id: str) -> dict | None:
    """
    Stars to'lovi muvaffaqiyatli bo'lganda ATOMIK bajariladi:
    faqat 'pending' holatdagi yozuv 'paid' bo'ladi (webhook ikki marta kelsa ham
    balans ikki marta to'lmaydi) va foydalanuvchi balansiga coins qo'shiladi.
    """
    async with aiosqlite.connect(config.db_path) as db:
        db.row_factory = aiosqlite.Row
        cur = await db.execute(
            "UPDATE topups SET status = 'paid', telegram_charge_id = ? "
            "WHERE id = ? AND user_id = ? AND payment_method = 'stars' AND status = 'pending'",
            (telegram_charge_id, topup_id, user_id),
        )
        if cur.rowcount == 0:
            await db.commit()
            return None  # allaqachon qayta ishlangan yoki topilmadi

        cur = await db.execute("SELECT * FROM topups WHERE id = ?", (topup_id,))
        row = await cur.fetchone()
        await db.execute(
            "UPDATE users SET balance = balance + ? WHERE telegram_id = ?",
            (row["coins"], user_id),
        )
        await db.commit()
        return dict(row)


async def refund_stars_topup(topup_id: int) -> dict | None:
    """
    Admin Stars to'lovini qaytarganda: status 'refunded' bo'ladi va berilgan
    tanga balansdan ayiriladi (balans yetmasa 0 gacha tushadi).
    Haqiqiy Stars refund'i Telegram API (refund_star_payment) orqali handler'da qilinadi.
    """
    async with aiosqlite.connect(config.db_path) as db:
        db.row_factory = aiosqlite.Row
        cur = await db.execute("SELECT * FROM topups WHERE id = ?", (topup_id,))
        row = await cur.fetchone()
        if not row or row["payment_method"] != "stars" or row["status"] != "paid":
            return None
        await db.execute("UPDATE topups SET status = 'refunded' WHERE id = ?", (topup_id,))
        await db.execute(
            "UPDATE users SET balance = MAX(0, balance - ?) WHERE telegram_id = ?",
            (row["coins"], row["user_id"]),
        )
        await db.commit()
        return dict(row)


async def attach_topup_screenshot(topup_id: int, file_id: str):
    async with aiosqlite.connect(config.db_path) as db:
        await db.execute(
            "UPDATE topups SET screenshot_file_id = ?, status = 'waiting_review' WHERE id = ?",
            (file_id, topup_id),
        )
        await db.commit()


async def get_topup(topup_id: int) -> dict | None:
    async with aiosqlite.connect(config.db_path) as db:
        db.row_factory = aiosqlite.Row
        cur = await db.execute("SELECT * FROM topups WHERE id = ?", (topup_id,))
        row = await cur.fetchone()
        return dict(row) if row else None


async def cancel_topup(topup_id: int, user_id: int) -> bool:
    """
    Foydalanuvchi o'zi bekor qilganda chaqiriladi. Faqat O'ZINING va hali
    ko'rib chiqilmagan to'lovini bekor qila oladi. Bekor qilinmasa noyob
    summa abadiy band bo'lib qolardi (unique_amount_taken hisobiga kiradi).
    """
    async with aiosqlite.connect(config.db_path) as db:
        cur = await db.execute(
            "UPDATE topups SET status = 'rejected' "
            "WHERE id = ? AND user_id = ? AND status IN ('pending', 'waiting_review')",
            (topup_id, user_id),
        )
        await db.commit()
        return cur.rowcount > 0


async def approve_topup(topup_id: int) -> dict | None:
    async with aiosqlite.connect(config.db_path) as db:
        db.row_factory = aiosqlite.Row
        cur = await db.execute("SELECT * FROM topups WHERE id = ?", (topup_id,))
        row = await cur.fetchone()
        # faqat hali ko'rib chiqilmagan to'lovni tasdiqlash mumkin —
        # aks holda ikki marta bosilsa balans ikki marta to'ldirilib ketadi
        if not row or row["status"] not in ("pending", "waiting_review"):
            return None
        await db.execute("UPDATE topups SET status = 'paid' WHERE id = ?", (topup_id,))
        # yangi (paketli) to'lovlarda coins > 0 — tanga qo'shiladi;
        # eski yozuvlarda coins = 0 bo'lishi mumkin — u holda amount qo'shiladi
        credit = row["coins"] if row["coins"] > 0 else row["amount"]
        await db.execute(
            "UPDATE users SET balance = balance + ? WHERE telegram_id = ?",
            (credit, row["user_id"]),
        )
        await db.commit()
        result = dict(row)
        result["credited_coins"] = credit
        return result


async def reject_topup(topup_id: int) -> dict | None:
    async with aiosqlite.connect(config.db_path) as db:
        db.row_factory = aiosqlite.Row
        cur = await db.execute("SELECT * FROM topups WHERE id = ?", (topup_id,))
        row = await cur.fetchone()
        # tasdiqlangan (balans qo'shilgan) to'lovni rad etib bo'lmaydi —
        # aks holda pul balansda qolib, status noto'g'ri bo'lib qoladi
        if not row or row["status"] not in ("pending", "waiting_review"):
            return None
        await db.execute("UPDATE topups SET status = 'rejected' WHERE id = ?", (topup_id,))
        await db.commit()
        return dict(row)


# ---------- to'lov paketlari (payment_packages) ----------

async def list_payment_packages(payment_method: str) -> list[dict]:
    """Faol paketlar ro'yxati (kichikdan kattaga)."""
    async with aiosqlite.connect(config.db_path) as db:
        db.row_factory = aiosqlite.Row
        cur = await db.execute(
            "SELECT * FROM payment_packages WHERE payment_method = ? AND active = 1 "
            "ORDER BY amount ASC",
            (payment_method,),
        )
        return [dict(r) for r in await cur.fetchall()]


async def list_all_payment_packages() -> list[dict]:
    """Admin uchun: barcha paketlar (faol/nofaol)."""
    async with aiosqlite.connect(config.db_path) as db:
        db.row_factory = aiosqlite.Row
        cur = await db.execute(
            "SELECT * FROM payment_packages ORDER BY payment_method, amount ASC"
        )
        return [dict(r) for r in await cur.fetchall()]


async def get_payment_package(package_id: int) -> dict | None:
    async with aiosqlite.connect(config.db_path) as db:
        db.row_factory = aiosqlite.Row
        cur = await db.execute("SELECT * FROM payment_packages WHERE id = ?", (package_id,))
        row = await cur.fetchone()
        return dict(row) if row else None


async def add_payment_package(payment_method: str, amount: int, coins: int) -> int:
    async with aiosqlite.connect(config.db_path) as db:
        cur = await db.execute(
            "INSERT INTO payment_packages (payment_method, amount, coins, active) VALUES (?, ?, ?, 1)",
            (payment_method, amount, coins),
        )
        await db.commit()
        return cur.lastrowid


async def update_payment_package(package_id: int, amount: int, coins: int):
    async with aiosqlite.connect(config.db_path) as db:
        await db.execute(
            "UPDATE payment_packages SET amount = ?, coins = ? WHERE id = ?",
            (amount, coins, package_id),
        )
        await db.commit()


async def toggle_payment_package(package_id: int) -> bool:
    """Paketni yoqadi/o'chiradi. Yangi holatni qaytaradi."""
    async with aiosqlite.connect(config.db_path) as db:
        await db.execute(
            "UPDATE payment_packages SET active = 1 - active WHERE id = ?", (package_id,)
        )
        await db.commit()
        cur = await db.execute(
            "SELECT active FROM payment_packages WHERE id = ?", (package_id,)
        )
        row = await cur.fetchone()
        return bool(row and row[0])


async def delete_payment_package(package_id: int):
    async with aiosqlite.connect(config.db_path) as db:
        await db.execute("DELETE FROM payment_packages WHERE id = ?", (package_id,))
        await db.commit()


async def add_skin(name: str, quality: str, price: int, steam_asset_id: str, stock: int, image_url: str = ""):
    async with aiosqlite.connect(config.db_path) as db:
        await db.execute(
            "INSERT INTO skins (name, quality, price, image_url, steam_asset_id, stock, active) "
            "VALUES (?, ?, ?, ?, ?, ?, 1)",
            (name, quality, price, image_url, steam_asset_id, stock),
        )
        await db.commit()


async def add_task(title: str, description: str, reward: int, task_type: str, target: str | None):
    async with aiosqlite.connect(config.db_path) as db:
        await db.execute(
            "INSERT INTO tasks (title, description, reward, task_type, target, active) VALUES (?, ?, ?, ?, ?, 1)",
            (title, description, reward, task_type, target),
        )
        await db.commit()


# ---------- promokodlar ----------

async def create_promo_code(code: str, reward: int, max_uses: int) -> bool:
    """Kod allaqachon mavjud bo'lsa False qaytaradi."""
    try:
        async with aiosqlite.connect(config.db_path) as db:
            await db.execute(
                "INSERT INTO promo_codes (code, reward, max_uses, created_at) VALUES (?, ?, ?, ?)",
                (code, reward, max_uses, int(time.time())),
            )
            await db.commit()
        return True
    except aiosqlite.IntegrityError:
        return False


async def redeem_promo_code(user_id: int, code: str) -> tuple[bool, str]:
    """
    Promokodni ishlatishga urinadi. (muvaffaqiyat, xabar_yoki_mukofot) qaytaradi.
    Bir xil foydalanuvchi bir kodni faqat 1 marta ishlata oladi (PRIMARY KEY orqali himoyalangan),
    va umumiy ishlatilish soni max_uses'dan oshmaydi.
    """
    async with aiosqlite.connect(config.db_path) as db:
        db.row_factory = aiosqlite.Row
        cur = await db.execute("SELECT * FROM promo_codes WHERE code = ?", (code,))
        promo = await cur.fetchone()
        if not promo or not promo["active"]:
            return False, "Bunday promokod topilmadi."

        # avval "band qilib qo'yamiz" — shu odam bu kodni oldin ishlatganmi tekshiramiz
        try:
            await db.execute(
                "INSERT INTO promo_redemptions (user_id, code, redeemed_at) VALUES (?, ?, ?)",
                (user_id, code, int(time.time())),
            )
        except aiosqlite.IntegrityError:
            return False, "Siz bu promokoddan avval foydalangansiz."

        # limitdan oshmaganini tekshirib, sanoqni oshiramiz (bir vaqtda ko'p odam bossa ham xato bo'lmasin uchun)
        cur = await db.execute(
            "UPDATE promo_codes SET used_count = used_count + 1 "
            "WHERE code = ? AND used_count < max_uses",
            (code,),
        )
        if cur.rowcount == 0:
            # limit tugagan — yozgan redemption'ni bekor qilamiz
            await db.execute(
                "DELETE FROM promo_redemptions WHERE user_id = ? AND code = ?", (user_id, code)
            )
            await db.commit()
            return False, "Bu promokodning limiti tugagan."

        await db.execute(
            "UPDATE users SET balance = balance + ? WHERE telegram_id = ?", (promo["reward"], user_id)
        )
        await db.commit()
        return True, str(promo["reward"])


async def stats_summary() -> dict:
    async with aiosqlite.connect(config.db_path) as db:
        cur = await db.execute("SELECT COUNT(*) FROM users")
        (users_count,) = await cur.fetchone()

        cur = await db.execute("SELECT COALESCE(SUM(balance), 0) FROM users")
        (total_balance,) = await cur.fetchone()

        cur = await db.execute("SELECT COUNT(*) FROM orders WHERE status = 'sent'")
        (orders_sent,) = await cur.fetchone()

        cur = await db.execute("SELECT COUNT(*) FROM orders WHERE status = 'failed'")
        (orders_failed,) = await cur.fetchone()

        cur = await db.execute("SELECT COUNT(*) FROM skins WHERE active = 1")
        (active_skins,) = await cur.fetchone()

        cur = await db.execute(
            "SELECT COALESCE(SUM(amount), 0) FROM topups WHERE status = 'paid' AND payment_method = 'uzs'"
        )
        (total_topups,) = await cur.fetchone()

        cur = await db.execute(
            "SELECT COALESCE(SUM(amount), 0) FROM topups WHERE status = 'paid' AND payment_method = 'stars'"
        )
        (total_stars,) = await cur.fetchone()

        return {
            "users_count": users_count,
            "total_balance": total_balance,
            "orders_sent": orders_sent,
            "orders_failed": orders_failed,
            "active_skins": active_skins,
            "total_topups": total_topups,
            "total_stars": total_stars,
        }


# ---------- kunlik bonus ----------

async def claim_daily_bonus(telegram_id: int, amount: int, cooldown_seconds: int = 86400) -> tuple[bool, int]:
    """
    Kunlik bonusni olishga urinadi.
    Qaytaradi: (muvaffaqiyat, qolgan_soniya).
    Muvaffaqiyatli bo'lsa qolgan_soniya = 0 bo'ladi.
    """
    now = int(time.time())
    async with aiosqlite.connect(config.db_path) as db:
        db.row_factory = aiosqlite.Row
        cur = await db.execute(
            "SELECT last_daily_bonus FROM users WHERE telegram_id = ?", (telegram_id,)
        )
        row = await cur.fetchone()
        if not row:
            return False, 0

        elapsed = now - row["last_daily_bonus"]
        if elapsed < cooldown_seconds:
            return False, cooldown_seconds - elapsed

        # atomik yangilash — bir vaqtda ikki marta bosilsa ham faqat bittasi o'tadi
        cur = await db.execute(
            "UPDATE users SET balance = balance + ?, last_daily_bonus = ? "
            "WHERE telegram_id = ? AND last_daily_bonus = ?",
            (amount, now, telegram_id, row["last_daily_bonus"]),
        )
        if cur.rowcount == 0:
            return False, cooldown_seconds
        await db.commit()
        return True, 0


# ---------- tasodifiy skin (faqat admin belgilagan arzon skinlar) ----------

async def draw_random_skin() -> dict | None:
    """
    Random pool'dagi (in_random_pool = 1) faol va omborda bor skinlardan
    tasodifiy bittasini qaytaradi. Qimmat skinlar bu yerga hech qachon tushmaydi —
    faqat admin qo'lda belgilagan skinlar qatnashadi.
    """
    async with aiosqlite.connect(config.db_path) as db:
        db.row_factory = aiosqlite.Row
        cur = await db.execute(
            "SELECT * FROM skins WHERE active = 1 AND stock > 0 AND in_random_pool = 1"
        )
        rows = await cur.fetchall()
        if not rows:
            return None
        return dict(random.choice(rows))


async def set_random_pool(skin_id: int, in_pool: bool):
    async with aiosqlite.connect(config.db_path) as db:
        await db.execute(
            "UPDATE skins SET in_random_pool = ? WHERE id = ?", (1 if in_pool else 0, skin_id)
        )
        await db.commit()


async def list_all_skins() -> list[dict]:
    """Admin uchun: barcha faol skinlar (random pool holatini boshqarish uchun)."""
    async with aiosqlite.connect(config.db_path) as db:
        db.row_factory = aiosqlite.Row
        cur = await db.execute("SELECT * FROM skins WHERE active = 1 ORDER BY price ASC")
        return [dict(r) for r in await cur.fetchall()]


async def count_random_pool() -> int:
    async with aiosqlite.connect(config.db_path) as db:
        cur = await db.execute(
            "SELECT COUNT(*) FROM skins WHERE active = 1 AND stock > 0 AND in_random_pool = 1"
        )
        (n,) = await cur.fetchone()
        return n


# ---------- buyurtmalar tarixi ----------

async def list_user_orders(user_id: int, limit: int = 10) -> list[dict]:
    async with aiosqlite.connect(config.db_path) as db:
        db.row_factory = aiosqlite.Row
        cur = await db.execute(
            "SELECT o.*, s.name AS skin_name FROM orders o "
            "LEFT JOIN skins s ON s.id = o.skin_id "
            "WHERE o.user_id = ? ORDER BY o.created_at DESC LIMIT ?",
            (user_id, limit),
        )
        return [dict(r) for r in await cur.fetchall()]


async def list_user_topups(user_id: int, limit: int = 10) -> list[dict]:
    async with aiosqlite.connect(config.db_path) as db:
        db.row_factory = aiosqlite.Row
        cur = await db.execute(
            "SELECT * FROM topups WHERE user_id = ? ORDER BY created_at DESC LIMIT ?",
            (user_id, limit),
        )
        return [dict(r) for r in await cur.fetchall()]


# ---------- top reyting ----------

async def top_referrers(limit: int = 10) -> list[dict]:
    async with aiosqlite.connect(config.db_path) as db:
        db.row_factory = aiosqlite.Row
        cur = await db.execute(
            "SELECT u.telegram_id, u.username, COUNT(r.id) AS ref_count "
            "FROM users u JOIN users r ON r.referrer_id = u.telegram_id "
            "GROUP BY u.telegram_id ORDER BY ref_count DESC LIMIT ?",
            (limit,),
        )
        return [dict(r) for r in await cur.fetchall()]


async def top_balances(limit: int = 10) -> list[dict]:
    async with aiosqlite.connect(config.db_path) as db:
        db.row_factory = aiosqlite.Row
        cur = await db.execute(
            "SELECT telegram_id, username, balance FROM users "
            "WHERE banned = 0 ORDER BY balance DESC LIMIT ?",
            (limit,),
        )
        return [dict(r) for r in await cur.fetchall()]


# ---------- admin: balans boshqarish va ban ----------

async def find_user(query: str) -> dict | None:
    """Telegram ID (raqam) yoki @username bo'yicha foydalanuvchini topadi."""
    async with aiosqlite.connect(config.db_path) as db:
        db.row_factory = aiosqlite.Row
        q = query.strip().lstrip("@")
        if q.isdigit():
            cur = await db.execute("SELECT * FROM users WHERE telegram_id = ?", (int(q),))
        else:
            cur = await db.execute("SELECT * FROM users WHERE username = ? COLLATE NOCASE", (q,))
        row = await cur.fetchone()
        return dict(row) if row else None


async def set_banned(telegram_id: int, banned: bool):
    async with aiosqlite.connect(config.db_path) as db:
        await db.execute(
            "UPDATE users SET banned = ? WHERE telegram_id = ?", (1 if banned else 0, telegram_id)
        )
        await db.commit()
