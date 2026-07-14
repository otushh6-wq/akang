"""
Bazani boshlang'ich ma'lumotlar (namunaviy vazifa va skinlar) bilan to'ldirish uchun.
Ishlatish: python seed.py
"""
import asyncio
import aiosqlite
from config import config
import database as db


async def seed():
    await db.init_db()
    async with aiosqlite.connect(config.db_path) as conn:
        await conn.execute(
            "INSERT INTO tasks (title, description, reward, task_type, target, active) VALUES (?, ?, ?, ?, ?, 1)",
            ("Kanalimizga obuna bo'ling", "Rasmiy kanalimizga qo'shiling", 50, "channel_subscribe", "@csthx"),
        )
        await conn.execute(
            "INSERT INTO skins (name, quality, price, image_url, steam_asset_id, stock, active) "
            "VALUES (?, ?, ?, ?, ?, ?, 1)",
            ("FAMAS | Palma", "Немного поношенное", 90, "", "PUT_REAL_ASSET_ID_HERE", 1),
        )
        await conn.commit()
    print("Namunaviy vazifa va skin qo'shildi.")


if __name__ == "__main__":
    asyncio.run(seed())
