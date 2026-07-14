from aiogram.filters import BaseFilter
from aiogram.types import Message, CallbackQuery
from config import config


class IsAdmin(BaseFilter):
    """
    Faqat config.admin_ids ro'yxatidagi telegram_id'lar uchun True qaytaradi.
    Boshqa foydalanuvchilar uchun handler ishlamaydi — ular bunday buyruq
    borligini umuman bilmaydi.
    """
    async def __call__(self, event: Message | CallbackQuery) -> bool:
        user = event.from_user
        return user is not None and user.id in config.admin_ids
