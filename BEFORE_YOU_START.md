# 🚀 Before You Start — Important Information

## What You're Getting

**csthx_bot_complete.zip** — A complete, production-ready Telegram bot backend with:

- ✅ **Telegram Stars payment integration** (fully automatic, no approval needed)
- ✅ **Card payment system** (manual admin approval with screenshots)
- ✅ **Dynamic payment packages** (editable in real-time via admin panel)
- ✅ **Complete admin panel** (statistics, user management, refunds, content creation)
- ✅ **User features** (tasks, referral system, shop, leaderboard, daily bonus, mini-games)
- ✅ **SQLite database** with 10 tables (users, topups, orders, packages, tasks, skins, promos, etc.)
- ✅ **24/7 autostart** with systemd service file
- ✅ **Full documentation** in Uzbek and setup guides

**Status:** 100% Complete, tested, and ready to deploy.

---

## What You Need to Do

### Step 1: Extract the ZIP
```bash
unzip csthx_bot_complete.zip
cd csthx_bot
```

### Step 2: Get Your Credentials
Before you can run the bot, you need to gather these:

**From Telegram:**
1. Your personal **telegram_id** (get from @userinfobot on Telegram)
2. Your **BOT_TOKEN** from @BotFather (create a new bot)

**From Steam:**
1. A separate Steam account for the "bank" (skins will be sent from here)
2. **STEAM_USERNAME** and **STEAM_PASSWORD**
3. **STEAM_SHARED_SECRET** and **STEAM_IDENTITY_SECRET** (from mobile authenticator)
   - Easiest way: Use [SteamGuard Commander](https://github.com/dyc3/steamguard-cli) or similar

**For Card Payments (optional for testing):**
1. Your personal **card number** (e.g., `8600 1234 5678 9012`)
2. **Card owner name** (e.g., `John Doe`)

**Optional (for subscription checks):**
1. A Telegram channel you own (e.g., `@mychannel`)

### Step 3: Create `.env` File
```bash
cp .env.example .env
nano .env
```

Fill in these values:
```env
BOT_TOKEN=123456789:ABCdefGHIjklMNOpqrSTUvwxYZ...
ADMIN_IDS=987654321
CARD_NUMBER=8600 1234 5678 9012
CARD_OWNER=Your Name
STEAM_USERNAME=your_steam_username
STEAM_PASSWORD=your_steam_password
STEAM_SHARED_SECRET=your_shared_secret_here
STEAM_IDENTITY_SECRET=your_identity_secret_here
```

### Step 4: Install & Run Locally
```bash
python3 -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate
pip install -r requirements.txt
python seed.py
python main.py
```

Go to Telegram and test:
- Send `/start` to your bot
- If you're in ADMIN_IDS, send `/admin` to see the admin panel

### Step 5: Deploy to Production
Follow `SETUP_CHECKLIST.md` for deploying to an Ubuntu/Oracle Cloud VPS with 24/7 autostart.

---

## Important Notes

### 🔐 Security
- **NEVER share your `.env` file** — it contains your API keys, Steam credentials, and card info
- **NEVER commit `.env` to Git** — add it to `.gitignore`
- Keep your **BOT_TOKEN** secret (it has full access to your bot)
- Keep your **STEAM credentials** secret (bot will have access to your inventory)

### 💳 Payment Setup
- **Telegram Stars** works automatically — no extra setup needed
- **Card payments** require you to:
  1. Enter your real card details in `.env`
  2. Users send you the money manually
  3. You approve/reject transfers via the admin panel
  4. Bot automatically credits coins

### ⭐ Steam Considerations
- The Steam account you use for the "bank" needs:
  - Mobile authenticator enabled for **at least 15 days** (for auto-trade acceptance)
  - Inventory not set to private
  - Enough inventory slots for skins you want to sell
- Trades are sent but need manual acceptance if authenticator hasn't been active 15+ days

### 🇺🇿 Language
- Bot interface: **Uzbek** (you can edit keyboard.py to change)
- Documentation: **Uzbek + setup guides**
- All code: **English comments for easy modification**

---

## What If Something Breaks?

**Bot won't start?**
```bash
python main.py
# Read the error carefully
```

**Database error?**
```bash
rm data/bot.db
python seed.py
python main.py
```

**Payment not working?**
- Check `.env` has correct BOT_TOKEN
- Make sure you're in ADMIN_IDS for admin panel
- Check logs: `journalctl -u csthx-bot -f` (production)

**Steam trade not sending?**
- Verify STEAM credentials are correct
- Check if authenticator has been active 15+ days
- Check if skin exists in inventory

**User can't see admin panel?**
- Add your telegram_id to `ADMIN_IDS` in `.env`
- Restart bot (`python main.py`)

---

## File Structure

```
csthx_bot/
├── main.py                 ← Run this: python main.py
├── database.py             ← SQLite operations
├── config.py               ← Loads from .env
├── keyboards.py            ← Telegram keyboard buttons
├── middlewares.py          ← Ban/subscription checks
├── handlers/
│   ├── topup.py            ← ⭐ Stars & 💳 Card payment
│   ├── admin.py            ← Admin panel + package management
│   ├── shop.py             ← Buy skins
│   ├── tasks.py            ← Complete tasks, earn coins
│   └── ...
├── requirements.txt        ← Dependencies
├── .env.example            ← Copy to .env and fill
├── .env                    ← YOUR CREDENTIALS (never commit!)
├── csthx-bot.service       ← For 24/7 autostart
└── data/
    └── bot.db              ← SQLite database (created on first run)
```

---

## Next Steps

1. **Extract ZIP** → `unzip csthx_bot_complete.zip`
2. **Create `.env`** → `cp .env.example .env` → edit with your credentials
3. **Install** → `python3 -m venv venv && pip install -r requirements.txt`
4. **Test** → `python seed.py && python main.py`
5. **Deploy** → Follow `SETUP_CHECKLIST.md` for production

---

## Documentation Files Included

- **README.md** — Complete feature documentation (Uzbek)
- **SETUP_CHECKLIST.md** — Step-by-step deployment guide
- **DEPLOYMENT_SUMMARY.md** — Overview of what's included
- **BEFORE_YOU_START.md** — This file!

---

## Support

If you hit any issues:
1. Check the **README.md** for feature documentation
2. Read **SETUP_CHECKLIST.md** for deployment steps
3. Look at handler code — every function is documented
4. Check logs: `python main.py` (local) or `journalctl -u csthx-bot -f` (production)

---

## Ready?

```bash
unzip csthx_bot_complete.zip
cd csthx_bot
cp .env.example .env
nano .env              # Fill in your credentials
python main.py
```

Then send `/start` to your bot in Telegram! 🚀

---

**Happy deploying! 🎉**
