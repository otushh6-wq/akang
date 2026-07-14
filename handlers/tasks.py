from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from aiogram.exceptions import TelegramBadRequest

import database as db
from keyboards import task_keyboard

router = Router()


@router.message(F.text == "📋 Vazifalar")
async def show_tasks(message: Message):
    tasks = await db.list_active_tasks()
    if not tasks:
        await message.answer("Hozircha vazifalar yo'q. Tez orada qo'shiladi, kuzatib boring!")
        return

    for task in tasks:
        done = await db.is_task_completed(message.from_user.id, task["id"])
        status = " ✅ bajarilgan" if done else ""
        text = f"🎯 {task['title']}{status}\n{task['description'] or ''}\n\n💰 Mukofot: {task['reward']} tanga"
        await message.answer(
            text, reply_markup=None if done else task_keyboard(task["id"])
        )


@router.callback_query(F.data.startswith("task_check:"))
async def check_task(callback: CallbackQuery):
    task_id = int(callback.data.split(":")[1])
    user_id = callback.from_user.id

    if await db.is_task_completed(user_id, task_id):
        await callback.answer("Bu vazifa allaqachon bajarilgan ✅", show_alert=True)
        return

    tasks = await db.list_active_tasks()
    task = next((t for t in tasks if t["id"] == task_id), None)
    if not task:
        await callback.answer("Vazifa topilmadi.", show_alert=True)
        return

    ok = True
    if task["task_type"] == "channel_subscribe" and task["target"]:
        try:
            member = await callback.bot.get_chat_member(task["target"], user_id)
            ok = member.status not in ("left", "kicked")
        except TelegramBadRequest:
            ok = False

    if not ok:
        await callback.answer(
            f"❌ Avval {task['target']} kanaliga obuna bo'ling, so'ng qayta tekshiring.",
            show_alert=True,
        )
        return

    await db.complete_task(user_id, task_id, task["reward"])
    referrer_id = await db.maybe_unlock_referral_bonus(user_id)

    await callback.answer(f"✅ Vazifa bajarildi! +{task['reward']} tanga", show_alert=True)
    if callback.message:
        await callback.message.edit_reply_markup(reply_markup=None)

    if referrer_id:
        try:
            await callback.bot.send_message(
                referrer_id, "🎉 Taklif qilgan do'stingiz vazifa bajardi — sizga referal bonus qo'shildi!"
            )
        except Exception:
            pass
