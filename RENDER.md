# ☁️ Render'ga ulash (bepul Web Service)

Bot kodi Render rejimiga tayyor: `PORT` berilsa `/health` server ochiladi va
bot polling'i o'sha jarayonda ishlaydi.

## 1-qadam — GitHub repo (papka ozir commit qilingan)

1. [github.com/new](https://github.com/new) — repo nomi: `XXLORIX_STORE_BOT`
   (public yoki private, bo'sh repo yarating — README qo'shmang).
2. PowerShell'da shu papkada:

```powershell
cd C:\Users\yoldo\XXLORIX_STORE_BOT
git remote add origin https://github.com/SIZNING_USERNAME/XXLORIX_STORE_BOT.git
git branch -M main
git push -u origin main
```

> `.env`, `.venv` va `shop.db` `.gitignore`da — GitHub'ga ketmaydi. ✅

## 2-qadam — Render'da Blueprint yaratish

1. [dashboard.render.com/blueprint/new?repo=https://github.com/SIZNING_USERNAME/XXLORIX_STORE_BOT](https://dashboard.render.com/blueprint/new?repo=https://github.com/SIZNING_USERNAME/XXLORIX_STORE_BOT)
   manzilini oching → GitHub hisobingizni ulang → shu reposni tanlang.
2. Render `render.yaml`ni o'zi topadi. Faqat **`BOT_TOKEN`** so'raladi —
   `.env` faylidagi tokenni o'sha yerga yozing (chatda yubormang).
3. **Apply** → deploy boshlanadi. Logs'da quyidagilar chiqishi kerak:

```
Bot ishga tushdi: @XXLORIX_STORE_BOT
Health server PORT=10000 da ochildi
Start polling
```

Xizmat manzili: `https://xxlorix-store-bot.onrender.com/health` → *"ishlayapti"* yozuvi chiqsa hammasi OK.

## 3-qadam — MAHALLIY botni to'xtatish (muhim!)

Render deploy bo'lgach, kompyuteringizdagi botni to'xtating —
aks holda ikkita nusxa yangilanishlarni o'zaro bo'lishib oladi:

```
stop_local.bat   (yoki menga "mahalliyni o'chir" deb yozing)
```

## 4-qadam — Uxlab qolmasligi uchun (ixtiyoriy, bepul)

Render free web service ~15 daqiqa harakatsizlikdan uxlab qoladi.
[uptimerobot.com](https://uptimerobot.com)da bepul monitor yarating:
`HTTP(s)` turi, URL = `https://xxlorix-store-bot.onrender.com/health`, interval 5 daqiqa.
Shunda bot doim uyg'oq bo'ladi.

## Eslatma — baza haqida

Render'da fayl tizimi vaqtinchalik (ephemeral): **redeployda `shop.db`
tozalanadi** — admin paneldan o'zgartirgan narx/chegirmalar standart
qiymatlarga qaytadi (karta ma'lumotlari env'dan yana keladi), buyurtmalar
tarixi saqlanmaydi. Doimiy saqlash kerak bo'lsa, Render Persistent Disk
(pullik) yoki tashqi baza (masalan, bepul Neon.tech — keyinroq ulash mumkin).
