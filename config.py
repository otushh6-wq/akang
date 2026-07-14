"""
Bot sozlamalari.
Barcha maxfiy qiymatlarni (token, parol) muhit o'zgaruvchilari (.env) orqali bering,
kodning ichiga yozib qo'ymang.
"""
import os
from dataclasses import dataclass, field
from dotenv import load_dotenv

load_dotenv()  # loyiha papkasidagi .env faylini o'qiydi


def _parse_admin_ids(raw: str) -> list[int]:
    if not raw:
        return []
    return [int(x.strip()) for x in raw.split(",") if x.strip()]


@dataclass
class Config:
    bot_token: str = os.getenv("BOT_TOKEN", "")
    db_path: str = os.getenv("DB_PATH", "bot.db")

    # majburiy obuna bo'lishi kerak bo'lgan kanal (masalan @csthx)
    required_channel: str = os.getenv("REQUIRED_CHANNEL", "")

    # referal uchun bonus (tanga)
    referral_bonus_referrer: int = int(os.getenv("REF_BONUS_REFERRER", "100"))
    referral_bonus_referred: int = int(os.getenv("REF_BONUS_REFERRED", "100"))

    # kunlik bonus (tanga) va qayta olish oralig'i (soniya)
    daily_bonus_amount: int = int(os.getenv("DAILY_BONUS_AMOUNT", "25"))
    daily_bonus_cooldown: int = int(os.getenv("DAILY_BONUS_COOLDOWN", "86400"))

    # tasodifiy skin narxi (tanga). Faqat admin belgilagan arzon skinlar tushadi.
    random_skin_price: int = int(os.getenv("RANDOM_SKIN_PRICE", "300"))

    admin_ids: list[int] = field(default_factory=lambda: _parse_admin_ids(os.getenv("ADMIN_IDS", "")))

    # Qo'lda (karta orqali) balans to'ldirish sozlamalari
    card_number: str = os.getenv("CARD_NUMBER", "0000 0000 0000 0000")
    card_owner: str = os.getenv("CARD_OWNER", "F.I.SH.")
    min_topup_amount: int = int(os.getenv("MIN_TOPUP_AMOUNT", "1000"))

    # Steam "bank" akkaunt ma'lumotlari (skin yuboruvchi bot akkaunt)
    steam_username: str = os.getenv("STEAM_USERNAME", "")
    steam_password: str = os.getenv("STEAM_PASSWORD", "")
    steam_shared_secret: str = os.getenv("STEAM_SHARED_SECRET", "")
    steam_identity_secret: str = os.getenv("STEAM_IDENTITY_SECRET", "")
    steam_api_key: str = os.getenv("STEAM_API_KEY", "")


config = Config()
