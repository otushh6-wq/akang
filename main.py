import asyncio
import logging

from aiogram import Bot, Dispatcher
from aiogram.fsm.storage.memory import MemoryStorage

from config import config
import database as db

from handlers import (
    start,
    tasks,
    referral,
    shop,
    topup,
    trade_url,
    promo,
    admin,
    daily,
    history,
    leaderboard,
    random_skin,
)
from middlewares import BanMiddleware, SubscriptionMiddleware

logging.basicConfig(level=logging.INFO)


async def main():
    if not config.bot_token:
        raise RuntimeError("BOT_TOKEN .env faylida ko'rsatilmagan!")

    await db.init_db()

    bot = Bot(token=config.bot_token)
    dp = Dispatcher(storage=MemoryStorage())

    # Global middleware'lar: avval ban tekshiruvi, keyin majburiy obuna.
    # Message va CallbackQuery'ning ikkalasiga ham ulanadi.
    dp.message.middleware(BanMiddleware())
    dp.callback_query.middleware(BanMiddleware())
    dp.message.middleware(SubscriptionMiddleware())
    dp.callback_query.middleware(SubscriptionMiddleware())

    # admin va promokod routerlari birinchi bo'lishi kerak — shunda ularning
    # FSM bosqichlari (masalan "skin nomini kiriting") boshqa oddiy tugma
    # matnlari bilan chalkashib ketmaydi
    dp.include_router(admin.router)
    dp.include_router(promo.router)

    dp.include_router(start.router)
    dp.include_router(trade_url.router)
    dp.include_router(tasks.router)
    dp.include_router(referral.router)
    dp.include_router(shop.router)
    dp.include_router(topup.router)
    dp.include_router(daily.router)
    dp.include_router(history.router)
    dp.include_router(leaderboard.router)
    dp.include_router(random_skin.router)

    await bot.delete_webhook(drop_pending_updates=True)
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
