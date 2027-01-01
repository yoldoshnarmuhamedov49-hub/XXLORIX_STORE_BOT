# 👑 XXLORIX STORE BOT

Telegram Stars, Telegram Premium, Robux, Roblox Plus, PUBG UC / Prime do'koni boti.

## Ishga tushirish

Eng oson yo'l: **`run.bat` ni ikki marta bosing** (kutubxonani o'rnatib, botni ishga tushiradi).

Yoki qo'lda:

```bat
py -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\python bot.py
```

> `.env` faylida `BOT_TOKEN`, `ADMIN_ID` va karta ma'lumotlari turishi kerak.
> Bir vaqtda botni faqat BITTA joyda ishga tushiring, bo'lmasa xabarlar aralashib ketadi.

## Foydalanuvchi qanday xarid qiladi?

1. 🛒 **Do'kon** → kategoriya tanlaydi (Stars / Premium / Robux / Plus / PUBG UC / Pass)
2. Mahsulotni tanlaydi, xohlasa **promo-kod** kiritadi
3. Bot **Uzum karta** ma'lumotlari va summani ko'rsatadi (📋 nusxalash tugmasi bilan)
4. Foydalanuvchi pul o'tkazadi va bittasini bosadi:
   - 📸 **Chek yuborish** — skrinshot rasmini yuboradi, admin tekshiradi
   - ✅ **Cheksiz davom etish** — bot avto-tasdiqlaydi, yetkazish boshlanadi
5. Bot yetkazish ma'lumotini so'raydi:
   - ⭐️ Stars/Premium → telefon raqam yoki `@username`
   - 🧱 Robux/Plus → Roblox login (nik), parol, 2-bosqichli tasdiqlash bormi?
   - 🎮 UC/Pass → PUBG ID (+ ixtiyoriy nik)
6. Buyurtma adminga (sizga) to'liq ma'lumot bilan tushadi. Siz kartadan pulni
   tekshirib (chek rasmiga qarang yoki Uzumdan balansni ko'ring), mahsulotni
   yetkazasiz va **«✅ Yetkazildi»** tugmasini bosasiz — foydalanuvchiga
   «tushdi» xabari ketadi. Robux paroli bazadan o'chiriladi.

## Admin panel (`/admin` yoki 👑 Admin Panel tugmasi)

- 📊 **Statistika** — foydalanuvchilar, buyurtmalar, daromad
- 📦 **Kutilayotgan buyurtmalar** — ochib, ✅ yetkazildi / ❌ rad etish
- 💳 **Karta sozlamalari** — karta raqami, ism, bankni o'zgartirish
- 💰 **Narxlarni o'zgartirish** — har bir mahsulot narxini alohida
- 🏷 **Chegirmalar** — kategoriya bo'yicha % (Robux, UC, Stars...)
- 🎟 **Promo-kodlar** — yaratish (`KOD:FOIZ:SONI`, masalan `XXLORIX20:20:10`), o'chirish
- 📢 **Xabar yuborish** — barcha foydalanuvchilarga matn yoki rasmli xabar
- 📞 **Qo'llab-quvvatlash matni** — «Qo'llab-quvvatlash» tugmasidagi matn

Narxlar `shop.db` bazasida saqlanadi — admin paneldan o'zgartirsangiz, botni
qayta ishga tushirish shart emas.

## Muhim eslatmalar

- ⚠️ **Token xavfsizligi:** token chatda ochiq yozilgan edi. Ishlatib bo'lgach
  BotFather'da (`/revoke`) tokenni yangilab, `.env`ga yozib qo'ying.
- ⚠️ **«Avto-tasdiq»** Uzum bank API bilan ulanmagani uchun bot to'lovni bankdan
  tekshira olmaydi — «cheksiz» bo'limida foydalanuvchi pul o'tkazdim deb tasdiqlaydi,
  siz esa «✅ Yetkazildi»ni bosishdan oldin kartangizdan pulni tekshiring.
  Chekli rejimda esa rasm sizga keladi.
- 🔐 Robux paroli foydalanuvchi xabaridan o'chiriladi (imkon bo'lsa) va buyurtma
  yakunlangach bazadan ham o'chiriladi. Foydalanuvchiga ham parolni almashtirish
  tavsiya qilinadi (botda shu haqda ogohlantirish bor).
- 🗄 Baza: `shop.db` (SQLite). Uni zaxira qilib qo'ysangiz, foydalanuvchilar
  va buyurtmalar tarixi saqlanadi.
