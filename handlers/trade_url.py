import re
from aiogram import Router, F
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import Message, CallbackQuery
from aiogram.types import ReplyKeyboardRemove

import database as db
from keyboards import main_menu

router = Router()

TRADE_URL_RE = re.compile(r"^https://steamcommunity\.com/tradeoffer/new/\?partner=\d+&token=\w+$")


class TradeUrlState(StatesGroup):
    waiting_for_url = State()


@router.message(F.text == "/tradeurl")
async def ask_trade_url(message: Message, state: FSMContext):
    await message.answer(
        "Steam trade-URL manzilingizni yuboring.\n\n"
        "Uni shu yerdan topasiz: Steam → Inventar → Sozlamalar (tishli g'ildirakcha) → "
        "Predlojeniya obmena.",
        reply_markup=ReplyKeyboardRemove(),
    )
    await state.set_state(TradeUrlState.waiting_for_url)


@router.message(TradeUrlState.waiting_for_url)
async def save_trade_url(message: Message, state: FSMContext):
    url = message.text.strip()
    if not TRADE_URL_RE.match(url):
        await message.answer(
            "❌ Bu to'g'ri trade-URL ko'rinishida emas. Qaytadan urinib ko'ring, "
            "yoki https://steamcommunity.com/tradeoffer/new/?partner=...&token=... shaklida bo'lishi kerak."
        )
        return

    await db.set_trade_url(message.from_user.id, url)
    await state.clear()
    await message.answer("✅ Trade-URL saqlandi!", reply_markup=main_menu)
