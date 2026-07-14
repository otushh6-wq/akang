"""
📦 Buyurtmalarim: foydalanuvchining oxirgi buyurtmalari va to'lovlari tarixi.
"""
from datetime import datetime

from aiogram import Router, F
from aiogram.types import Message

import database as db

router = Router()

ORDER_STATUS = {
    "pending": "⏳ kutilmoqda",
    "sent": "✅ yuborilgan",
    "failed": "❌ muvaffaqiyatsiz",
    "refunded": "↩️ qaytarilgan",
}

TOPUP_STATUS = {
    "pending": "⏳ kutilmoqda",
    "waiting_review": "🔍 tekshirilmoqda",
    "paid": "✅ tasdiqlangan",
    "rejected": "❌ rad etilgan",
    "refunded": "↩️ qaytarilgan",
}


def _fmt(n: int) -> str:
    return f"{n:,}".replace(",", " ")


def _fmt_date(ts: int) -> str:
    return datetime.fromtimestamp(ts).strftime("%d.%m.%Y %H:%M")


@router.message(F.text == "📦 Buyurtmalarim")
async def show_history(message: Message):
    orders = await db.list_user_orders(message.from_user.id, limit=10)
    topups = await db.list_user_topups(message.from_user.id, limit=10)

    if not orders and not topups:
        await message.answer("📦 Sizda hali buyurtma va to'lovlar yo'q.")
        return

    lines = []

    if orders:
        lines.append("📦 Oxirgi buyurtmalar:\n")
        for o in orders:
            source = " 🎲" if o.get("source") == "random" else ""
            status = ORDER_STATUS.get(o["status"], o["status"])
            lines.append(
                f"#{o['id']} — {o['skin_name'] or 'Skin'}{source}\n"
                f"   {o['price']} tanga · {status} · {_fmt_date(o['created_at'])}"
            )
        lines.append("")

    if topups:
        lines.append("💳 Oxirgi to'lovlar:\n")
        for t in topups:
            status = TOPUP_STATUS.get(t["status"], t["status"])
            if t.get("payment_method") == "stars":
                amount_str = f"{_fmt(t['amount'])} ⭐"
            else:
                amount_str = f"{_fmt(t['amount'])} so'm"
            coins = t.get("coins") or 0
            coins_str = f" → {_fmt(coins)} tanga" if coins > 0 else ""
            lines.append(
                f"#{t['id']} — {amount_str}{coins_str} · {status} · {_fmt_date(t['created_at'])}"
            )

    await message.answer("\n".join(lines))
