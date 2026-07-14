from aiogram import Router, F
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import CallbackQuery, Message

import database as db
from keyboards import main_menu

router = Router()


class PromoState(StatesGroup):
    waiting_for_code = State()


@router.callback_query(F.data == "open_promo")
async def ask_promo_code(callback: CallbackQuery, state: FSMContext):
    await callback.message.answer("🎁 Promokodni kiriting:")
    await state.set_state(PromoState.waiting_for_code)
    await callback.answer()


@router.callback_query(F.data == "open_tradeurl")
async def redirect_tradeurl(callback: CallbackQuery):
    await callback.message.answer("Trade-URL kiritish uchun /tradeurl buyrug'ini yuboring.")
    await callback.answer()


@router.message(PromoState.waiting_for_code)
async def apply_promo_code(message: Message, state: FSMContext):
    code = message.text.strip().upper()
    ok, result = await db.redeem_promo_code(message.from_user.id, code)
    await state.clear()

    if ok:
        await message.answer(f"✅ Promokod qabul qilindi! +{result} tanga balansingizga qo'shildi.", reply_markup=main_menu)
    else:
        await message.answer(f"❌ {result}", reply_markup=main_menu)
