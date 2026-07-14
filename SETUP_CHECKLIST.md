# 🚀 CSTHX BOT — DEPLOY CHECKLIST

## ✅ COMPLETE PACKAGE INCLUDES

- ✓ `csthx_bot/` — To'liq kod (database, handlers, middleware, async, SQLite)
- ✓ `requirements.txt` — Barcha kerakli kutubxonalar (aiogram 3.13.1, aiosqlite, python-dotenv, steam)
- ✓ `.env.example` — Template (BOT_TOKEN, ADMIN_IDS, CARD_NUMBER, STEAM sozlamalar)
- ✓ `README.md` — O'zbek tilida to'liq yo'riqnoma
- ✓ `csthx-bot.service` — Systemd fayli (24/7 ishlashi uchun)
- ✓ Telegram Stars to'lovi — FULLY INTEGRATED
- ✓ Karta to'lovi (manual confirm) — FULLY INTEGRATED
- ✓ Refund tizimi — admin `/admin` → ↩️ Stars refund
- ✓ Admin panel — paketlarni boshqarish, stats, skin qo'shish, promokod
- ✓ Database — users, topups, payment_packages, orders, tasks, skins, promos
- ✓ Smoke tested — barcha core functions sinov qilindi ✓

## 🔧 IMMEDIATE SETUP (5 minutes)

```bash
# 1. Download ZIP va extract qiling
unzip csthx_bot_complete.zip
cd csthx_bot

# 2. Environment tayyorlash
python3 -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate
pip install -r requirements.txt

# 3. .env faylini create qiling
cp .env.example .env

# 4. .env'ni edit qiling (CRITICAL):
# - BOT_TOKEN = @BotFather'dan olinadi
# - ADMIN_IDS = o'zingizning telegram_id'ingiz
# - CARD_NUMBER, CARD_OWNER = shaxsiy kartangiz (karta uchun)
# - STEAM_USERNAME, STEAM_PASSWORD = bank Steam akkaunt
# - STEAM_SHARED_SECRET, STEAM_IDENTITY_SECRET = mobil authenticator'dan

nano .env

# 5. Test uchun boshlang'ich data
python seed.py

# 6. Botni run qiling
python main.py

# Ctrl+C bilan stop qiling
```

## 🌐 PRODUCTION DEPLOY (Ubuntu/Oracle Cloud)

```bash
ssh ubuntu@YOUR_SERVER

# 1. Dependencies
sudo apt update && sudo apt install -y python3-pip python3-venv

# 2. Code
git clone <YOUR_REPO> csthx_bot
cd csthx_bot
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt

# 3. .env sozlash
nano .env   # barcha qiymatlarni to'ldiring!

# 4. Test
python seed.py
python main.py   # Ctrl+C to'xtatish)

# 5. 24/7 autostart (systemd)
sudo cp csthx-bot.service /etc/systemd/system/
sudo nano /etc/systemd/system/csthx-bot.service
# ExecStart va WorkingDirectory'ni o'zingizniki bilan almashtiring

sudo systemctl daemon-reload
sudo systemctl enable csthx-bot
sudo systemctl start csthx-bot

# Status tekshiring
sudo systemctl status csthx-bot
journalctl -u csthx-bot -f

# Logs
journalctl -u csthx-bot --lines=50
```

## 🎯 FIRST STEPS AFTER SETUP

1. **Telegram'da /admin buyrug'i yuboring**
   - Admin panel ochiladi (faqat ADMIN_IDS'dagi ID'lar uchun)
   - Vazifa/skin qo'shish bo'limiga kirib test data create qiling

2. **So'm paketlarini tekshiring**
   - `/admin` → 📦 To'lov paketlari
   - Boshlang'ich narxlar shu yerda (karta to'lovi uchun)

3. **Stars paketlari avtomatik tayyor**
   - Telegram Stars to'lovi ishlashi uchun qo'shimcha config kerak emas

4. **Foydalanuvchi orqali test qiling**
   - `/start` — profil, leaderboard, do'kon
   - `💳 Hisob to'ldirish` — Stars to'lovi sinang

## ⚠️ CRITICAL CHECKLIST

- [ ] BOT_TOKEN to'g'ri kirildi (.env)
- [ ] ADMIN_IDS'da sizning telegram_id'ingiz bor
- [ ] STEAM sozlamalar to'g'ri (bank akkaunt credential'lari)
- [ ] CARD_NUMBER, CARD_OWNER to'g'ri (karta uchun)
- [ ] `python seed.py` hatabosiz ishga tushdi
- [ ] `python main.py` hatasiz ishga tushdi
- [ ] Telegram'da /start response beradi
- [ ] /admin menyu ochiladi (admin ID'ga)
- [ ] Production'da systemd enabled va running

## 🆘 TROUBLESHOOTING

```bash
# Python o'rnatish
sudo apt install -y python3.11 python3.11-venv

# Logs ko'rish (real-time)
journalctl -u csthx-bot -f

# Manual restart
sudo systemctl restart csthx-bot

# venv activate qiling
source venv/bin/activate

# Requirements update
pip install -r requirements.txt --upgrade

# Database reset (test uchun)
rm data/bot.db
python seed.py
```

## 📞 SUPPORT

- Barcha handler'lar commented: `handlers/*.py`
- Database functions documented: `database.py` sections
- Config template: `.env.example`
- Production setup: `csthx-bot.service`

**READY TO DEPLOY! 🚀**
