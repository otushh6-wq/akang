"""
"Bank" Steam akkauntidan foydalanuvchiga skin yuboruvchi modul.

DIQQAT:
- Bu yerda ishlatilayotgan steampy kutubxonasi Steam'ning rasmiy bo'lmagan, lekin
  ochiq va keng qo'llaniladigan kutubxonasi — u FAQAT sizning o'z "bank" akkauntingiz
  bilan, o'sha akkauntning egasi sifatida ishlaydi. Boshqa birovning akkauntiga kirish
  yoki ruxsatsiz harakat qilish uchun emas.
- Ishlashi uchun quyidagilar SHART:
    1. Bank akkauntda kamida 15 kun oldin faollashtirilgan Steam mobil autentifikator
    2. .env faylida STEAM_USERNAME, STEAM_PASSWORD, STEAM_SHARED_SECRET,
       STEAM_IDENTITY_SECRET to'ldirilgan bo'lishi
    3. Bank akkauntda sotilayotgan itemlar haqiqatda mavjud bo'lishi
"""
import asyncio
from functools import lru_cache

from config import config

try:
    from steampy.client import SteamClient
except ImportError:  # steampy hali o'rnatilmagan bo'lsa ham bot ishga tushaversin
    SteamClient = None


@lru_cache(maxsize=1)
def _get_client():
    if SteamClient is None:
        raise RuntimeError("steampy o'rnatilmagan: pip install steampy")
    client = SteamClient(config.steam_api_key)
    client.login(
        config.steam_username,
        config.steam_password,
        {
            "shared_secret": config.steam_shared_secret,
            "identity_secret": config.steam_identity_secret,
        },
    )
    return client


def _send_trade_offer_sync(asset_id: str, trade_url: str):
    client = _get_client()
    # steampy'da item'lar 730 (CS2) app_id va context_id=2 bilan yuboriladi
    offer = client.make_offer_with_url(
        items_from_me=[{"assetid": asset_id, "appid": 730, "contextid": "2", "amount": 1}],
        items_from_them=[],
        trade_offer_url=trade_url,
        message="Csthx botdan sizga tabrik! Skiningizni yaxshi ishlatib qoling.",
    )
    return offer


async def send_skin_to_user(asset_id: str, trade_url: str) -> tuple[bool, str]:
    """
    Qaytaradi: (muvaffaqiyatli_bo'ldimi, trade_offer_id_yoki_xatolik_matni)
    Bloklovchi steampy chaqiruvini alohida threadda bajaramiz, shunda bot to'xtab qolmaydi.
    """
    try:
        offer = await asyncio.to_thread(_send_trade_offer_sync, asset_id, trade_url)
        offer_id = offer.get("tradeofferid") if isinstance(offer, dict) else str(offer)
        return True, str(offer_id)
    except Exception as e:
        return False, str(e)
