# Csthx uslubidagi CS2 skin bot

Bu loyiha: vazifa bajarish + referal orqali tanga yig'ish, do'kondan skin sotib olish
(sotib olingan zahoti Steam trade-URL'ga avtomatik yuboriladi), va real pul bilan
balans to'ldirish imkoniyatini beradi.

## 1. Serverni tayyorlash (Oracle Cloud "Always Free" yoki istalgan Ubuntu VPS)

```bash
ssh ubuntu@SERVER_IP

sudo apt update && sudo apt install -y python3-pip python3-venv git

git clone <sizning-github-repo-manzilingiz> csthx_bot
cd csthx_bot

python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

## 2. Sozlamalarni kiritish

```bash
cp .env.example .env
nano .env
```

`.env` faylida quyidagilarni albatta to'ldiring:
- `BOT_TOKEN` — @BotFather'dan olinadi
- `ADMIN_IDS` — o'zingizning telegram_id'ingiz (aks holda to'lov cheklari hech kimga bormaydi)
- `CARD_NUMBER`, `CARD_OWNER` — to'lov qabul qilinadigan karta (aks holda 0000 ... ko'rinadi)
- `STEAM_USERNAME`, `STEAM_PASSWORD`, `STEAM_SHARED_SECRET`, `STEAM_IDENTITY_SECRET` —
  skin yuboradigan "bank" Steam akkauntingiz ma'lumotlari (shared/identity secret
  mobil autentifikatorni sozlashda olinadi, masalan SDA yoki steamguard-cli orqali)

## 3. Boshlang'ich ma'lumotlar (test uchun 1 ta vazifa, 1 ta skin)

```bash
python seed.py
```

`seed.py`dagi `PUT_REAL_ASSET_ID_HERE`ni bank akkauntingizdagi haqiqiy item
asset_id'siga almashtiring (buni Steam inventar sahifasi manba kodidan yoki
Steam Web API orqali topasiz).

## 4. Sinov uchun ishga tushirish

```bash
python main.py
```

Agar xatoliksiz ishga tushsa, botga Telegram'da /start yozib sinab ko'ring.
`Ctrl+C` bilan to'xtatasiz.

## 5. Doimiy (24/7) ishlashi uchun systemd orqali sozlash

```bash
sudo cp csthx-bot.service /etc/systemd/system/
sudo nano /etc/systemd/system/csthx-bot.service   # yo'llarni o'zingizniki bilan almashtiring
sudo systemctl daemon-reload
sudo systemctl enable csthx-bot
sudo systemctl start csthx-bot

# holatini tekshirish
sudo systemctl status csthx-bot
# loglarni ko'rish
journalctl -u csthx-bot -f
```

## Balans to'ldirish — 2 xil usul (paketlar asosida)

Barcha narxlar `payment_packages` jadvalida saqlanadi va **admin panel orqali
kodga tegmasdan o'zgartiriladi** (`/admin` → 📦 To'lov paketlari).

Boshlang'ich paketlar (birinchi ishga tushirishda avtomatik yoziladi):

| 💳 So'm | Tanga | | ⭐ Stars | Tanga |
|---|---|---|---|---|
| 10 000 | 8 000 | | 50 | 4 200 |
| 25 000 | 20 000 | | 100 | 8 500 |
| 50 000 | 40 000 | | 250 | 21 500 |
| 100 000 | 80 000 | | 500 | 43 500 |
| 250 000 | 210 000 | | 1 000 | 88 000 |
| 500 000 | 430 000 | | 2 500 | 225 000 |
| 1 000 000 | 900 000 | | | |

### 1-usul: 💳 So'm (karta orqali, qo'lda tasdiqlash)

MChJ/YaTT ochmasdan ishlaydigan usul:

1. `.env` faylida o'z shaxsiy (yoki tashkilot) kartangizni ko'rsating:
   ```
   CARD_NUMBER=8600 1234 5678 9012
   CARD_OWNER=Familiya Ism
   ```
2. Foydalanuvchi "💳 Hisob to'ldirish" → "💳 So'm" ni bosadi va tayyor paketni tanlaydi
3. Bot paket summasiga tasodifiy 1-99 so'm qo'shib, **noyob summa** beradi (masalan
   100 000 so'mlik paket uchun "100 047 so'm o'tkazing" deydi). Bu — bank tarixida
   qaysi tranzaksiya qaysi foydalanuvchiniki ekanini aniqlash uchun kerak.
4. Foydalanuvchi to'lov qilib, "✅ To'lov qildim" tugmasini bosadi, so'ng chekning
   skrinshotini yuboradi
5. Skrinshot barcha `ADMIN_IDS`'dagi adminlarga "✅ Tasdiqlash / ❌ Rad etish"
   tugmalari bilan yuboriladi
6. Admin "Tasdiqlash" bossa — paketda ko'rsatilgan **tanga** avtomatik qo'shiladi

### 2-usul: ⭐ Telegram Stars (to'liq avtomatik)

Hech qanday qo'shimcha sozlash kerak emas — Stars to'lovlari Telegram'ning o'zi
orqali ishlaydi (`XTR` valyutasi, provider token TALAB QILINMAYDI):

1. Foydalanuvchi "💳 Hisob to'ldirish" → "⭐ Telegram Stars" ni bosadi, paket tanlaydi
2. Telegram'ning o'z to'lov oynasi (invoice) ochiladi
3. To'lov muvaffaqiyatli bo'lishi bilan tanga **avtomatik** qo'shiladi — admin kerak emas
4. Barcha adminlarga nazorat uchun xabar yuboriladi (charge ID bilan)
5. Kerak bo'lsa: `/admin` → ↩️ Stars refund → to'lov #ID sini kiriting — stars
   foydalanuvchiga qaytadi, berilgan tanga balansdan ayiriladi

Texnik himoyalar:
- `pre_checkout_query`da paket haqiqiyligi, egasi va summasi tekshiriladi
- `successful_payment` ATOMIK qayta ishlanadi — xabar ikki marta kelsa ham balans
  ikki marta to'lmaydi (idempotent)
- `telegram_payment_charge_id` bazada saqlanadi — refund faqat shu orqali mumkin
- To'lov xabarlari ban/obuna middleware'laridan har doim o'tadi — pul yo'qolmaydi
- Telegram qoidasiga ko'ra `/paysupport` buyrug'i mavjud

### 📦 Paketlarni boshqarish (admin)

`/admin` → 📦 To'lov paketlari:
- paket ustiga bosib **narx/tanga o'zgartirish** (masalan: `100000 80000`)
- **yoqish/o'chirish** (o'chirilgan paket foydalanuvchilarga ko'rinmaydi)
- **butunlay o'chirish** va **➕ yangi paket qo'shish** (so'm yoki stars)

**Muhim yuridik eslatma:** shaxsiy kartangizga muntazam va katta hajmda pul kelishi
(ayniqsa oyiga bir necha million so'mdan oshsa) bank/soliq nazoratiga tushishi
mumkin — O'zbekistonda jismoniy shaxs kartasi orqali tijorat faoliyati yuritish
uzoq muddatda muammoga sabab bo'lishi mumkin. Loyiha kichik miqyosda sinov
sifatida boshlanishi mumkin, lekin daromad barqaror o'sa boshlasa, YaTT ochib,
tijorat kartasiga (yoki keyinchalik Click/Payme'ga) o'tishni rejalashtiring.

## Admin panel (faqat sizga ko'rinadi)

Alohida sayt kerak emas — bot ichida, faqat `.env` faylidagi `ADMIN_IDS`
ro'yxatida turgan telegram_id'lar uchun maxsus buyruq ochiladi:

1. `.env` faylida o'zingizning telegram_id'ingizni kiriting:
   `ADMIN_IDS=123456789` (bir nechta admin bo'lsa vergul bilan: `111,222`)
   — o'z ID'ingizni bilmasangiz, Telegram'da @userinfobot'ga yozing.
2. Botga `/admin` buyrug'ini yuboring — sizga menyu chiqadi:
   - **Skin qo'shish** — nomi, sifati, narxi, Steam asset_id va soni ketma-ket so'raladi
   - **Vazifa qo'shish** — nomi, tavsifi, mukofoti va turi (kanalga obuna / qo'lda tasdiqlash)
   - **Promokod yaratish** — kod matni, mukofot miqdori va nechta kishi ishlata olishi
     (masalan 100 kishi ishlatsa bo'ladigan promokod uchun shu yerga 100 deb yozasiz)
   - **To'lov paketlari** — so'm va Stars paketlarining narxlarini boshqarish
   - **Stars refund** — Telegram Stars to'lovini qaytarish (to'lov #ID orqali)
   - **Statistika** — foydalanuvchilar soni, umumiy balans, yuborilgan/xato
     buyurtmalar, jami so'm va Stars to'lovlari

Boshqa (admin bo'lmagan) foydalanuvchilar `/admin` buyrug'ini yuborsa ham hech
narsa bo'lmaydi — bot ularga bunday funksiya borligini bildirmaydi.

Foydalanuvchi tomonida promokod kiritish: Profil bo'limi → 🎁 Promokod tugmasi.

## Muhim eslatmalar

1. **Steam mobil autentifikator** bank akkauntda kamida 15 kun oldin
   faollashtirilgan bo'lishi shart, aks holda trade avtomatik tasdiqlanmaydi.
2. **To'lov chekini diqqat bilan tekshiring** — foydalanuvchi yuborgan skrinshot
   soxta bo'lishi mumkin. Tasdiqlashdan oldin bank ilovangizda aynan ko'rsatilgan
   noyob summa kelganini ko'rib chiqing.
3. Do'kondagi har bir skin faqat bank akkauntda haqiqatda mavjud bo'lsagina
   sotilishi kerak — aks holda foydalanuvchiga to'lov qaytariladi (kod ichida
   bu holat allaqachon hisobga olingan).
4. Real pul bilan ishlaydigan tizim sifatida O'zbekiston qonunchiligi bo'yicha
   soliq/litsenziya talablarini alohida tekshirib chiqing.

## Loyiha tuzilishi

```
csthx_bot/
├── main.py                # botni ishga tushiruvchi fayl
├── config.py              # barcha sozlamalar (.env orqali)
├── database.py            # SQLite bilan ishlash
├── keyboards.py           # tugmalar
├── middlewares.py         # ban va majburiy obuna tekshiruvi
├── filters.py             # IsAdmin filtri
├── steam_worker.py        # Steam'ga trade yuborish
├── seed.py                # test uchun boshlang'ich ma'lumot
├── handlers/
│   ├── start.py           # /start, profil, obuna tekshirish
│   ├── trade_url.py       # trade-URL kiritish
│   ├── tasks.py           # vazifalar
│   ├── referral.py        # referal
│   ├── shop.py            # do'kon, kategoriya filtri va sotib olish
│   ├── topup.py           # balans to'ldirish (karta + Telegram Stars)
│   ├── promo.py           # promokodlar
│   ├── admin.py           # admin panel
│   ├── daily.py           # kunlik bonus
│   ├── history.py         # buyurtmalar/to'lovlar tarixi
│   ├── leaderboard.py     # top reyting
│   └── random_skin.py     # tasodifiy skin o'yini
├── requirements.txt
├── .env.example
└── csthx-bot.service      # systemd fayli (24/7 ishlashi uchun)
```
