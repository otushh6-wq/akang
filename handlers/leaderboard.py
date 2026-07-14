"""
🏆 Top reyting: eng ko'p referal taklif qilganlar va eng katta balansga egalar.
Maxfiylik uchun username bo'lmasa ID qisman yashiriladi.
"""
from aiogram import Router, F
from aiogram.types import Message

import database as db

router = Router()

MEDALS = ["🥇", "🥈", "🥉"]


def _display_name(row: dict) -> str:
    if row.get("username"):
        return f"@{row['username']}"
    tid = str(row["telegram_id"])
    return f"ID {tid[:3]}***{tid[-2:]}" if len(tid) > 5 else f"ID {tid}"


def _rank(i: int) -> str:
    return MEDALS[i] if i < len(MEDALS) else f"{i + 1}."


@router.message(F.text == "🏆 Reyting")
async def show_leaderboard(message: Message):
    referrers = await db.top_referrers(limit=10)
    balances = await db.top_balances(limit=10)

    lines = ["🏆 Top reyting\n"]

    lines.append("🤝 Eng ko'p taklif qilganlar:")
    if referrers:
        for i, r in enumerate(referrers):
            lines.append(f"{_rank(i)} {_display_name(r)} — {r['ref_count']} ta taklif")
    else:
        lines.append("Hozircha hech kim taklif qilmagan.")

    lines.append("")
    lines.append("💰 Eng katta balanslar:")
    if balances:
        for i, b in enumerate(balances):
            lines.append(f"{_rank(i)} {_display_name(b)} — {b['balance']} tanga")
    else:
        lines.append("Hozircha bo'sh.")

    await message.answer("\n".join(lines))
