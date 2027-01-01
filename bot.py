# -*- coding: utf-8 -*-
r"""
XXLORIX STORE BOT (@XXLORIX_STORE_BOT)
Telegram Stars, Premium, Robux, Roblox Plus, PUBG UC / Prime do'koni.

To'lov: Uzum karta orqali. Foydalanuvchi chek rasmini yuborishi yoki
"chek siz" tugmasi bilan avto-tasdiqlashi mumkin, keyin yetkazish
ma'lumotlari (telefon / Roblox login / PUBG ID) bot orqali yig'ilib,
buyurtma admin paneliga tushadi. Admin yakuniy tasdiqlashni bosadi.

Ishga tushirish:  py bot.py   (yoki .venv\Scripts\python bot.py)
"""
import asyncio
import json
import logging
import math
import os
import re

from aiogram import Bot, Dispatcher, F
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.filters import Command, CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.types import (
    BotCommand,
    CallbackQuery,
    CopyTextButton,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    Message,
    ReplyKeyboardMarkup,
    KeyboardButton,
)

import config
import database as db

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)
logger = logging.getLogger("xxlorix_bot")

PAGE_SIZE = 8

BTN_SHOP = "🛒 Do'kon"
BTN_ORDERS = "📦 Buyurtmalarim"
BTN_SUPPORT = "📞 Qo'llab-quvvatlash"
BTN_INFO = "ℹ️ Ma'lumot"
BTN_ADMIN = "👑 Admin Panel"

STATUS_TEXT = {
    "awaiting_payment": "💳 To'lov kutilmoqda",
    "awaiting_data": "📝 Ma'lumot kutilmoqda",
    "pending_admin": "⏳ Admin bajarishi kutilmoqda",
    "completed": "✅ Yetkazildi",
    "rejected": "❌ Rad etildi",
    "cancelled": "✖️ Bekor qilindi",
}

DELIVERY_LABELS = {
    "phone": "📱 Telefon / username",
    "roblox_login": "🎮 Roblox login (nik)",
    "password": "🔑 Parol",
    "twofa": "🛡 2-bosqichli tasdiqlash",
    "pubg_id": "🎮 PUBG ID",
    "pubg_nick": "👤 PUBG nik",
}

DONE_TEXT = {
    "stars": "🎉 Tabriklaymiz! ⭐️Stars hisobingizga tushdi!",
    "premium": "🎉 Tabriklaymiz! 👑Premium hisobingizga faollashdi!",
    "robux": "🎉 Tabriklaymiz! 🧱Robux hisobingizga tushdi!",
    "plus": "🎉 Tabriklaymiz! 🎖Roblox Plus hisobingizga faollashdi!",
    "uc": "🎉 Tabriklaymiz! 🎮UC hisobingizga tushdi!",
    "pubg_pass": "🎉 Tabriklaymiz! 🎫Prime/Pass hisobingizga faollashdi!",
}


class OrderStates(StatesGroup):
    waiting_promo_input = State()
    waiting_payment = State()
    waiting_receipt = State()
    waiting_phone = State()
    waiting_roblox_login = State()
    waiting_roblox_password = State()
    waiting_2fa_choice = State()
    waiting_2fa_info = State()
    waiting_pubg_id = State()
    waiting_pubg_nick = State()


class AdminStates(StatesGroup):
    waiting_card_number = State()
    waiting_card_holder = State()
    waiting_card_bank = State()
    waiting_new_price = State()
    waiting_discount = State()
    waiting_promo_create = State()
    waiting_broadcast = State()
    waiting_support = State()


# ---------------------------------------------------------------- yordamchi
def is_admin(user_id: int) -> bool:
    return user_id == config.ADMIN_ID


def money(amount) -> str:
    return f"{int(amount):,}".replace(",", " ") + " so'm"


def apply_percent_discount(price: int, percent: int) -> int:
    if not percent:
        return price
    discounted = round(price * (100 - percent) / 100 / 100.0) * 100
    return max(discounted, 100)


def final_price(product) -> tuple[int, int]:
    """(yakuniy narx, kategoriya chegirmasi %)"""
    disc = db.get_discount(product["category"])
    return apply_percent_discount(int(product["price"]), disc), disc


def format_card(number: str) -> str:
    digits = re.sub(r"\D", "", number or "")
    if len(digits) == 16:
        return " ".join(digits[i:i + 4] for i in range(0, 16, 4))
    return number or "-" 


def main_menu_kb(user_id: int) -> ReplyKeyboardMarkup:
    rows = [
        [KeyboardButton(text=BTN_SHOP)],
        [KeyboardButton(text=BTN_ORDERS)],
        [KeyboardButton(text=BTN_SUPPORT), KeyboardButton(text=BTN_INFO)],
    ]
    if is_admin(user_id):
        rows.insert(1, [KeyboardButton(text=BTN_ADMIN)])
    return ReplyKeyboardMarkup(keyboard=rows, resize_keyboard=True)


def shop_menu_kb() -> InlineKeyboardMarkup:
    rows = []
    cats = list(db.CATEGORIES.items())
    for i in range(0, len(cats), 2):
        row = []
        for key, label in cats[i:i + 2]:
            row.append(InlineKeyboardButton(text=label, callback_data=f"cat:{key}:0"))
        rows.append(row)
    return InlineKeyboardMarkup(inline_keyboard=rows)


def product_list_kb(category: str, page: int) -> InlineKeyboardMarkup:
    products = db.list_products(category)
    total_pages = max(1, math.ceil(len(products) / PAGE_SIZE))
    page = min(max(page, 0), total_pages - 1)
    chunk = products[page * PAGE_SIZE:(page + 1) * PAGE_SIZE]
    rows = []
    for i in range(0, len(chunk), 2):
        row = []
        for prod in chunk[i:i + 2]:
            price, disc = final_price(prod)
            label = prod["name"]
            if disc:
                label += f" 🔥-{disc}%"
            row.append(
                InlineKeyboardButton(
                    text=f"{label} • {money(price)}",
                    callback_data=f"prod:{prod['id']}:{page}",
                )
            )
        rows.append(row)
    nav = []
    if page > 0:
        nav.append(InlineKeyboardButton(text="◀️ Oldingi", callback_data=f"cat:{category}:{page - 1}"))
    if page < total_pages - 1:
        nav.append(InlineKeyboardButton(text="Keyingi ▶️", callback_data=f"cat:{category}:{page + 1}"))
    if nav:
        rows.append(nav)
    rows.append([InlineKeyboardButton(text="⬅️ Kategoriyalar", callback_data="shop")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def product_detail_text(product) -> str:
    price, disc = final_price(product)
    text = f"{db.CATEGORIES.get(product['category'], '')}\n\n📦 <b>{product['name']}</b>\n"
    if disc:
        text += f"💰 Narx: <s>{money(product['price'])}</s> → <b>{money(price)}</b> (🔥-{disc}%)\n"
    else:
        text += f"💰 Narx: <b>{money(product['price'])}</b>\n"
    text += "\nSotib olish uchun pastdagi tugmani bosing."
    return text


def payment_text(order) -> str:
    card_number = format_card(db.get_setting("card_number", config.DEFAULT_CARD_NUMBER))
    holder = db.get_setting("card_holder", config.DEFAULT_CARD_HOLDER)
    bank = db.get_setting("card_bank", config.DEFAULT_CARD_BANK)
    text = (
        "💳 <b>To'lov qilish uchun karta ma'lumotlari:</b>\n\n"
        f"🏦 Bank: {bank}\n"
        f"💳 Karta raqami: <code>{card_number}</code>\n"
        f"👤 Ism: {holder}\n\n"
        f"📦 Mahsulot: <b>{order['product_name']}</b>\n"
    )
    if int(order["promo_percent"] or 0):
        text += f"🎟 Promo-kod ({order['promo_code']}): -{order['promo_percent']}%\n"
    elif int(order["discount_percent"] or 0):
        text += f"🔥 Chegirma: -{order['discount_percent']}%\n"
    text += (
        f"💰 <b>To'lov summasi: {money(order['price_final'])}</b>\n\n"
        "Pulni o'tkazgach pastdagi tugmalardan birini bosing:\n"
        "📸 — chek rasmini yuborasiz (admin tasdiqlaydi)\n"
        "✅ — cheksiz davom etasiz (avto-tasdiq, admin kartani tekshiradi)"
    )
    return text


def payment_kb(order_id: int) -> InlineKeyboardMarkup:
    card_number = format_card(db.get_setting("card_number", config.DEFAULT_CARD_NUMBER))
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="📋 Karta raqamini nusxalash",
                                  copy_text=CopyTextButton(text=card_number))],
            [InlineKeyboardButton(text="📸 To'ladim — chek yuboraman",
                                  callback_data=f"pay:receipt:{order_id}")],
            [InlineKeyboardButton(text="✅ To'ladim — cheksiz davom etish",
                                  callback_data=f"pay:auto:{order_id}")],
            [InlineKeyboardButton(text="❌ Buyurtmani bekor qilish",
                                  callback_data=f"order:cancel:{order_id}")],
        ]
    )


def admin_order_kb(order_id: int) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text="✅ Yetkazildi", callback_data=f"adm:done:{order_id}"),
                InlineKeyboardButton(text="❌ Rad etish", callback_data=f"adm:reject:{order_id}"),
            ]
        ]
    )


def delivery_lines(order) -> str:
    raw = order["delivery_data"] or "{}"
    try:
        data = json.loads(raw)
    except ValueError:
        data = {}
    if not data:
        return "— (hali kiritilmagan)"
    lines = []
    for key, label in DELIVERY_LABELS.items():
        if key in data:
            lines.append(f"{label}: <code>{data[key]}</code>")
    extra = {k: v for k, v in data.items() if k not in DELIVERY_LABELS}
    for k, v in extra.items():
        lines.append(f"{k}: <code>{v}</code>")
    return "\n".join(lines)


def admin_order_text(order) -> str:
    pay = "📸 Chek yubladi" if order["payment_method"] == "receipt" else "✅ Cheksiz (avto)"
    if order["payment_method"] == "auto":
        pay += "\n⚠️ <b>Chek yo'q — kartangiz balansini tekshirib tasdiqlang!</b>"
    user_link = f"@{order['username']}" if order["username"] else "—"
    return (
        f"🛒 <b>Yangi buyurtma #{order['id']}</b>\n\n"
        f"👤 Foydalanuvchi: {user_link} (ID: <code>{order['user_id']}</code>)\n"
        f"📦 Mahsulot: <b>{order['product_name']}</b>\n"
        f"💰 Summa: <b>{money(order['price_final'])}</b>\n"
        f"💳 To'lov: {pay}\n\n"
        f"📋 <b>Yetkazish ma'lumotlari:</b>\n{delivery_lines(order)}"
    )


async def safe_edit(message: Message, text: str, kb=None):
    try:
        await message.edit_text(text, reply_markup=kb)
    except Exception:
        try:
            await message.answer(text, reply_markup=kb)
        except Exception:
            logger.debug("edit/answer failed", exc_info=True)


async def _count_promo_once(fsm: FSMContext, order) -> None:
    data = await fsm.get_data()
    if data.get("promo_counted") or not order or not order["promo_code"]:
        return
    db.use_promo(order["promo_code"])
    await fsm.update_data(promo_counted=True)


async def confirm_payment(message: Message, fsm: FSMContext, order, method: str,
                          receipt_file_id: str | None = None):
    """To'lov bosqichi tugadi -> yetkazish ma'lumotlarini so'rash."""
    db.update_order(
        order["id"], status="awaiting_data", payment_method=method,
        receipt_file_id=receipt_file_id,
    )
    await _count_promo_once(fsm, order)
    await start_delivery(message, fsm, order["id"], order["category"])


async def start_delivery(message: Message, fsm: FSMContext, order_id: int, category: str):
    await fsm.update_data(order_id=order_id)
    if category in ("stars", "premium"):
        await fsm.set_state(OrderStates.waiting_phone)
        await message.answer(
            "✅ <b>To'lov qabul qilindi!</b>\n\n"
            "📱 Endi <b>Telegram telefon raqamingizni</b> yoki <b>@username</b>ingizni yuboring "
            "(⭐️Stars / 👑Premium shu manzilga yuboriladi):"
        )
    elif category in ("robux", "plus"):
        await fsm.set_state(OrderStates.waiting_roblox_login)
        await message.answer(
            "✅ <b>To'lov qabul qilindi!</b>\n\n"
            "🎮 Endi <b>Roblox login</b>ingizni (nik yoki email) yuboring:"
        )
    else:  # uc, pubg_pass
        await fsm.set_state(OrderStates.waiting_pubg_id)
        await message.answer(
            "✅ <b>To'lov qabul qilindi!</b>\n\n"
            "🎮 Endi <b>PUBG ID</b> raqamingizni (o'yin ichidagi ID) yuboring:"
        )


async def finish_order(bot: Bot, message: Message, fsm: FSMContext):
    """Yetkazish ma'lumoti to'plandi -> buyurtmani adminga yuborish."""
    data = await fsm.get_data()
    order_id = data.get("order_id")
    delivery = data.get("delivery") or {}
    if not order_id:
        await fsm.clear()
        return
    order = db.get_order(order_id)
    if not order:
        await fsm.clear()
        return
    db.update_order(order_id, status="pending_admin", delivery_data=delivery)
    order = db.get_order(order_id)
    await fsm.clear()
    await message.answer(
        f"🎉 <b>Buyurtma #{order_id} qabul qilindi!</b>\n"
        f"📦 {order['product_name']} — {money(order['price_final'])}\n\n"
        "⏳ Admin ma'lumotlarni tekshirib, mahsulotni yetkazadi. "
        "Holatni «📦 Buyurtmalarim» bo'limida ko'rishingiz mumkin.",
        reply_markup=main_menu_kb(int(order["user_id"])),
    )
    text = admin_order_text(order)
    try:
        if order["receipt_file_id"]:
            await bot.send_photo(
                config.ADMIN_ID, order["receipt_file_id"],
                caption=text[:1020], reply_markup=admin_order_kb(order_id),
            )
        else:
            await bot.send_message(
                config.ADMIN_ID, text, reply_markup=admin_order_kb(order_id)
            )
    except Exception:
        logger.exception("Adminga buyurtma yuborilmadi: %s", order_id)


async def _save_delivery(fsm: FSMContext, key: str, value) -> dict:
    data = await fsm.get_data()
    delivery = dict(data.get("delivery") or {})
    delivery[key] = value
    await fsm.update_data(delivery=delivery)
    return delivery


# ---------------------------------------------------------------- bot obyektlari
bot = Bot(
    token=config.BOT_TOKEN or "invalid-token-for-import-test",
    default=DefaultBotProperties(parse_mode=ParseMode.HTML),
)
dp = Dispatcher(storage=MemoryStorage())


# ================================================================ START / MENU
@dp.message(CommandStart())
async def cmd_start(message: Message, state: FSMContext):
    await state.clear()
    user = message.from_user
    db.upsert_user(user.id, user.username, user.first_name)
    await message.answer(
        "👋 <b>XXLORIX STORE</b>'ga xush kelibsiz!\n\n"
        "⭐️ Telegram Stars va Premium\n"
        "🧱 Robux va Roblox Plus\n"
        "🎮 PUBG UC, Prime va Royale Pass\n\n"
        "🛒 Xarid qilish uchun pastdagi <b>«🛒 Do'kon»</b> tugmasini bosing.\n"
        "💳 To'lov: Uzum karta orqali.",
        reply_markup=main_menu_kb(user.id),
    )


@dp.message(Command("shop"))
async def cmd_shop(message: Message, state: FSMContext):
    await state.clear()
    db.upsert_user(message.from_user.id, message.from_user.username,
                   message.from_user.first_name)
    await message.answer("🛒 <b>Kategoriyani tanlang:</b>", reply_markup=shop_menu_kb())


@dp.message(Command("cancel"))
async def cmd_cancel(message: Message, state: FSMContext):
    data = await state.get_data()
    order_id = data.get("order_id")
    if order_id:
        order = db.get_order(order_id)
        if order and order["status"] in ("awaiting_payment", "awaiting_data"):
            db.update_order(order_id, status="cancelled")
    await state.clear()
    await message.answer("✅ Bekor qilindi.", reply_markup=main_menu_kb(message.from_user.id))


@dp.callback_query(F.data == "shop")
async def cb_shop(call: CallbackQuery):
    await call.answer()
    await safe_edit(call.message, "🛒 <b>Kategoriyani tanlang:</b>", shop_menu_kb())


@dp.callback_query(F.data.startswith("cat:"))
async def cb_category(call: CallbackQuery):
    await call.answer()
    _, category, page = call.data.split(":")
    if category not in db.CATEGORIES:
        return
    title = db.CATEGORIES[category]
    disc = db.get_discount(category)
    text = f"{title}"
    if disc:
        text += f"\n🔥 Barcha mahsulotlarga -{disc}% chegirma!"
    await safe_edit(call.message, text, product_list_kb(category, int(page)))


@dp.callback_query(F.data.startswith("prod:"))
async def cb_product(call: CallbackQuery):
    await call.answer()
    _, product_id, page = call.data.split(":")
    product = db.get_product(product_id)
    if not product:
        await call.answer("Mahsulot topilmadi", show_alert=True)
        return
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🛒 Sotib olish", callback_data=f"buy:{product_id}")],
        [InlineKeyboardButton(text="⬅️ Orqaga", callback_data=f"cat:{product['category']}:{page}")],
    ])
    await safe_edit(call.message, product_detail_text(product), kb)


# ================================================================ XARID / TO'LOV
@dp.callback_query(F.data.startswith("buy:"))
async def cb_buy(call: CallbackQuery, state: FSMContext):
    await call.answer()
    product_id = call.data.split(":", 1)[1]
    product = db.get_product(product_id)
    if not product:
        return
    await state.clear()
    await state.update_data(product_id=product_id, delivery={}, promo_counted=False)
    await state.set_state(OrderStates.waiting_promo_input)
    price, disc = final_price(product)
    text = (
        f"📦 <b>{product['name']}</b>\n"
        f"💰 To'lov summasi: <b>{money(price)}</b>"
        + (f" (🔥-{disc}% chegirma bilan)" if disc else "")
        + "\n\n🎟 <b>Promo-kodingiz bormi?</b>"
    )
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🎟 Ha, promo-kod kiritaman", callback_data="promo:yes")],
        [InlineKeyboardButton(text="❌ Yo'q, promosiz davom etish", callback_data="promo:no")],
    ])
    await safe_edit(call.message, text, kb)


async def create_and_show_payment(message: Message, fsm: FSMContext, user_id: int,
                                  username: str | None,
                                  promo_code: str | None = None, promo_percent: int = 0):
    data = await fsm.get_data()
    product = db.get_product(data.get("product_id", ""))
    if not product:
        await fsm.clear()
        await message.answer("⚠️ Mahsulot topilmadi. «🛒 Do'kon»dan qayta tanlang.",
                             reply_markup=main_menu_kb(user_id))
        return
    price, cat_disc = final_price(product)
    final = apply_percent_discount(price, promo_percent) if promo_percent else price
    order_id = db.create_order(
        user_id=user_id,
        username=username,
        category=product["category"],
        product_id=product["id"],
        product_name=product["name"],
        price_original=int(product["price"]),
        price_final=final,
        discount_percent=cat_disc,
        promo_code=promo_code,
        promo_percent=promo_percent,
    )
    order = db.get_order(order_id)
    await fsm.update_data(order_id=order_id, promo_counted=False)
    await fsm.set_state(OrderStates.waiting_payment)
    await message.answer(payment_text(order), reply_markup=payment_kb(order_id))


@dp.callback_query(OrderStates.waiting_promo_input, F.data == "promo:yes")
async def cb_promo_yes(call: CallbackQuery, state: FSMContext):
    await call.answer()
    await safe_edit(
        call.message,
        "🎟 <b>Promo-kodingizni yozib yuboring</b> (masalan: <code>XXLORIX20</code>):\n\n"
        "Bekor qilish uchun «❌ Yo'q» tugmasini bosing. 👇",
        InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="❌ Yo'q, promosiz", callback_data="promo:no")]
        ]),
    )


@dp.callback_query(F.data == "promo:no")
async def cb_promo_no_in_any_state(call: CallbackQuery, state: FSMContext):
    await call.answer()
    await create_and_show_payment(call.message, state, call.from_user.id,
                                  call.from_user.username)


@dp.message(OrderStates.waiting_promo_input)
async def got_promo_code(message: Message, state: FSMContext):
    code = (message.text or "").strip().upper()
    promo = db.get_promo(code) if code else None
    if not promo:
        await message.answer("⚠️ Promo-kod topilmadi yoki muddati o'tgan. Qayta yozib ko'ring "
                             "yoki promosiz davom etish tugmasini bosing.")
        return
    if int(promo["uses_left"]) == 0:
        await message.answer("⚠️ Bu promo-kodning limiti tugagan. Boshqa kod yozing.")
        return
    await create_and_show_payment(message, state, message.from_user.id,
                                  message.from_user.username, promo_code=code,
                                  promo_percent=int(promo["percent"]))


@dp.callback_query(F.data.startswith("order:cancel:"))
async def cb_cancel_order(call: CallbackQuery, state: FSMContext):
    await call.answer()
    order_id = int(call.data.split(":")[2])
    order = db.get_order(order_id)
    if order and order["user_id"] == call.from_user.id \
            and order["status"] in ("awaiting_payment", "awaiting_data"):
        db.update_order(order_id, status="cancelled")
        db.wipe_password(order_id)
    await state.clear()
    await safe_edit(call.message, "❌ Buyurtma bekor qilindi.\nYana xarid qilish uchun «🛒 Do'kon»ni bosing.")


@dp.callback_query(F.data.startswith("pay:receipt:"))
async def cb_pay_receipt(call: CallbackQuery, state: FSMContext):
    order_id = int(call.data.split(":")[2])
    order = db.get_order(order_id)
    if not order or order["user_id"] != call.from_user.id:
        await call.answer("Buyurtma topilmadi", show_alert=True)
        return
    if order["status"] != "awaiting_payment":
        await call.answer("Bu buyurtma allaqachon ishlovda", show_alert=True)
        return
    await call.answer()
    await state.update_data(order_id=order_id)
    await state.set_state(OrderStates.waiting_receipt)
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="✅ Cheksiz davom etish", callback_data=f"pay:auto:{order_id}")],
        [InlineKeyboardButton(text="❌ Bekor qilish", callback_data=f"order:cancel:{order_id}")],
    ])
    await call.message.answer(
        "📸 <b>To'lov chekini (skrinshot) rasm qilib yuboring.</b>\n"
        "Admin chekni tekshirib tasdiqlaydi va keyin yetkazish ma'lumotlari so'raladi.",
        reply_markup=kb,
    )


@dp.callback_query(F.data.startswith("pay:auto:"))
async def cb_pay_auto(call: CallbackQuery, state: FSMContext):
    order_id = int(call.data.split(":")[2])
    order = db.get_order(order_id)
    if not order or order["user_id"] != call.from_user.id:
        await call.answer("Buyurtma topilmadi", show_alert=True)
        return
    if order["status"] != "awaiting_payment":
        await call.answer("Bu buyurtma allaqachon ishlovda", show_alert=True)
        return
    await call.answer()
    await state.update_data(order_id=order_id)
    await confirm_payment(call.message, state, order, method="auto")


@dp.message(OrderStates.waiting_receipt)
async def got_receipt(message: Message, state: FSMContext):
    data = await state.get_data()
    order_id = data.get("order_id")
    order = db.get_order(order_id) if order_id else None
    if not order or order["status"] != "awaiting_payment":
        await state.clear()
        await message.answer("⚠️ Buyurtma topilmadi. «🛒 Do'kon»dan qayta boshlang.",
                             reply_markup=main_menu_kb(message.from_user.id))
        return
    file_id = None
    if message.photo:
        file_id = message.photo[-1].file_id
    elif message.document:
        file_id = message.document.file_id
    if not file_id:
        await message.answer("📸 Iltimos, chekni <b>rasm</b> qilib yuboring "
                             "(yoki «✅ Cheksiz davom etish» tugmasini bosing).")
        return
    await confirm_payment(message, state, order, method="receipt", receipt_file_id=file_id)


# ================================================================ YETKAZISH MA'LUMOTLARI
@dp.message(OrderStates.waiting_phone)
async def got_phone(message: Message, state: FSMContext):
    text = (message.text or "").strip()
    if len(text) < 5:
        await message.answer("⚠️ Telefon raqam yoki @username ni to'g'ri yozib yuboring.")
        return
    await _save_delivery(state, "phone", text)
    await finish_order(message.bot, message, state)


@dp.message(OrderStates.waiting_roblox_login)
async def got_roblox_login(message: Message, state: FSMContext):
    text = (message.text or "").strip()
    if len(text) < 3:
        await message.answer("⚠️ Roblox loginni (nik) yozib yuboring.")
        return
    await _save_delivery(state, "roblox_login", text)
    await state.set_state(OrderStates.waiting_roblox_password)
    await message.answer(
        "🔑 Endi <b>Roblox parolingizni</b> yuboring.\n\n"
        "⚠️ Parol faqat shu buyurtmani bajarish uchun ishlatiladi va "
        "buyurtma yakunlangach bazadan o'chiriladi. Xavfsizlik uchun "
        "buyurtmadan keyin parolni almashtirib qo'ying."
    )


@dp.message(OrderStates.waiting_roblox_password)
async def got_roblox_password(message: Message, state: FSMContext):
    text = (message.text or "").strip()
    if len(text) < 3:
        await message.answer("⚠️ Parolni yozib yuboring.")
        return
    await _save_delivery(state, "password", text)
    try:
        await message.delete()
    except Exception:
        pass  # bot shaxsiy chatda foydalanuvchi xabarini o'chira olmasligi mumkin
    await state.set_state(OrderStates.waiting_2fa_choice)
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="✅ Ha, yoqilgan", callback_data="twofa:yes")],
        [InlineKeyboardButton(text="❌ Yo'q, yoqilmagan", callback_data="twofa:no")],
    ])
    await message.answer("🛡 <b>2-bosqichli tasdiqlash (2FA) yoqilganmi?</b>", reply_markup=kb)


@dp.callback_query(OrderStates.waiting_2fa_choice, F.data == "twofa:no")
async def cb_2fa_no(call: CallbackQuery, state: FSMContext):
    await call.answer()
    await _save_delivery(state, "twofa", "❌ Yo'q")
    await call.message.answer("✅ Ma'lumotlar qabul qilindi, buyurtmangiz tayyorlanmoqda...")
    await finish_order(call.bot, call.message, state)


@dp.callback_query(OrderStates.waiting_2fa_choice, F.data == "twofa:yes")
async def cb_2fa_yes(call: CallbackQuery, state: FSMContext):
    await call.answer()
    await state.set_state(OrderStates.waiting_2fa_info)
    await call.message.answer(
        "🛡 2-bosqichli tasdiqlash uchun <b>zaxira kodni</b> yoki tasdiqlash "
        "usulini yozib yuboring (masalan: «Authenticator ilovasida, kod: XXXX»):"
    )


@dp.message(OrderStates.waiting_2fa_info)
async def got_2fa_info(message: Message, state: FSMContext):
    text = (message.text or "").strip()
    if len(text) < 2:
        await message.answer("⚠️ Tasdiqlash usulini yozib yuboring.")
        return
    await _save_delivery(state, "twofa", f"✅ Ha: {text}")
    await finish_order(message.bot, message, state)


@dp.message(OrderStates.waiting_pubg_id)
async def got_pubg_id(message: Message, state: FSMContext):
    text = re.sub(r"\D", "", message.text or "")
    if len(text) < 5:
        await message.answer("⚠️ PUBG IDni to'g'ri yozing (o'yin ichidagi raqamli ID).")
        return
    await _save_delivery(state, "pubg_id", text)
    await state.set_state(OrderStates.waiting_pubg_nick)
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="⏭ Niksiz davom etish", callback_data="skip:nick")]
    ])
    await message.answer("👤 PUBG nikingizni ham yozib yuboring (ixtiyoriy):", reply_markup=kb)


@dp.message(OrderStates.waiting_pubg_nick)
async def got_pubg_nick(message: Message, state: FSMContext):
    text = (message.text or "").strip()
    if text:
        await _save_delivery(state, "pubg_nick", text)
    await finish_order(message.bot, message, state)


@dp.callback_query(F.data == "skip:nick")
async def cb_skip_nick(call: CallbackQuery, state: FSMContext):
    await call.answer()
    await finish_order(call.bot, call.message, state)


# ================================================================ ADMIN PANEL (kirishlar)
def admin_main_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="📊 Statistika", callback_data="adm:stats"),
         InlineKeyboardButton(text="📦 Kutilayotgan buyurtmalar", callback_data="adm:pending")],
        [InlineKeyboardButton(text="💳 Karta sozlamalari", callback_data="adm:card")],
        [InlineKeyboardButton(text="💰 Narxlarni o'zgartirish", callback_data="adm:prices")],
        [InlineKeyboardButton(text="🏷 Chegirmalar (%)", callback_data="adm:discounts")],
        [InlineKeyboardButton(text="🎟 Promo-kodlar", callback_data="adm:promos")],
        [InlineKeyboardButton(text="📢 Xabar yuborish (broadcast)", callback_data="adm:broadcast")],
        [InlineKeyboardButton(text="📞 Qo'llab-quvvatlash matni", callback_data="adm:support")],
    ])


async def show_admin_panel(message: Message, state: FSMContext):
    await state.clear()
    await message.answer(
        "👑 <b>Admin Panel</b>\n\nNarxlar, karta, chegirmalar va buyurtmalarni shu yerdan boshqarasiz.",
        reply_markup=admin_main_kb(),
    )


@dp.message(Command("admin"))
async def cmd_admin(message: Message, state: FSMContext):
    if not is_admin(message.from_user.id):
        await message.answer("⛔ Bu bo'lim faqat admin uchun.")
        return
    await show_admin_panel(message, state)


@dp.callback_query(F.data == "adm:main")
async def cb_admin_main(call: CallbackQuery, state: FSMContext):
    if not is_admin(call.from_user.id):
        await call.answer("⛔ Faqat admin", show_alert=True)
        return
    await call.answer()
    await state.clear()
    await safe_edit(
        call.message,
        "👑 <b>Admin Panel</b>\n\nNarxlar, karta, chegirmalar va buyurtmalarni shu yerdan boshqarasiz.",
        admin_main_kb(),
    )


def back_to_admin_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="⬅️ Admin Panel", callback_data="adm:main")]
    ])


@dp.callback_query(F.data == "adm:stats")
async def cb_admin_stats(call: CallbackQuery):
    if not is_admin(call.from_user.id):
        await call.answer("⛔ Faqat admin", show_alert=True)
        return
    await call.answer()
    s = db.stats()
    text = (
        "📊 <b>Statistika</b>\n\n"
        f"👥 Foydalanuvchilar: <b>{s['users']}</b>\n"
        f"📦 Jami buyurtmalar: <b>{s['orders_total']}</b>\n"
        f"✅ Bajarilgan: <b>{s['orders_done']}</b>\n"
        f"⏳ Kutilmoqda: <b>{s['orders_pending']}</b>\n"
        f"💰 Jami daromad (bajarilgan): <b>{money(s['revenue'])}</b>"
    )
    await safe_edit(call.message, text, back_to_admin_kb())


@dp.callback_query(F.data == "adm:pending")
async def cb_admin_pending(call: CallbackQuery):
    if not is_admin(call.from_user.id):
        await call.answer("⛔ Faqat admin", show_alert=True)
        return
    await call.answer()
    orders = db.pending_orders()
    if not orders:
        await safe_edit(call.message, "📦 Kutilayotgan buyurtmalar yo'q. 🎉", back_to_admin_kb())
        return
    rows = []
    for o in orders:
        rows.append([InlineKeyboardButton(
            text=f"#{o['id']} • {o['product_name']} • {money(o['price_final'])}",
            callback_data=f"adm:open:{o['id']}",
        )])
    rows.append([InlineKeyboardButton(text="⬅️ Admin Panel", callback_data="adm:main")])
    await safe_edit(call.message, "📦 <b>Kutilayotgan buyurtmalar:</b>",
                    InlineKeyboardMarkup(inline_keyboard=rows))


@dp.callback_query(F.data.startswith("adm:open:"))
async def cb_admin_open(call: CallbackQuery):
    if not is_admin(call.from_user.id):
        await call.answer("⛔ Faqat admin", show_alert=True)
        return
    await call.answer()
    order = db.get_order(int(call.data.split(":")[2]))
    if not order:
        return
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="✅ Yetkazildi", callback_data=f"adm:done:{order['id']}"),
         InlineKeyboardButton(text="❌ Rad etish", callback_data=f"adm:reject:{order['id']}")],
        [InlineKeyboardButton(text="⬅️ Kutilayotganlarga qaytish", callback_data="adm:pending")],
    ])
    await safe_edit(call.message, admin_order_text(order), kb)


@dp.callback_query(F.data.startswith("adm:done:"))
async def cb_admin_done(call: CallbackQuery):
    if not is_admin(call.from_user.id):
        await call.answer("⛔ Faqat admin", show_alert=True)
        return
    await call.answer()
    order_id = int(call.data.split(":")[2])
    order = db.get_order(order_id)
    if not order:
        return
    db.update_order(order_id, status="completed")
    db.wipe_password(order_id)  # parolni bazadan o'chirish
    done_text = DONE_TEXT.get(order["category"], "🎉 Buyurtmangiz yetkazildi!")
    try:
        await call.bot.send_message(order["user_id"], f"{done_text}\n\n📦 {order['product_name']} (#{order_id})")
    except Exception:
        logger.debug("foydalanuvchiga yetkazish xabar yuborilmadi", exc_info=True)
    await safe_edit(call.message, f"✅ <b>Buyurtma #{order_id} bajarildi.</b>\nFoydalanuvchiga xabar yuborildi.\n"
                                  "(Roblox paroli bazadan o'chirildi)")


@dp.callback_query(F.data.startswith("adm:reject:"))
async def cb_admin_reject(call: CallbackQuery):
    if not is_admin(call.from_user.id):
        await call.answer("⛔ Faqat admin", show_alert=True)
        return
    await call.answer()
    order_id = int(call.data.split(":")[2])
    order = db.get_order(order_id)
    if not order:
        return
    db.update_order(order_id, status="rejected")
    db.wipe_password(order_id)
    try:
        await call.bot.send_message(
            order["user_id"],
            f"❌ Buyurtmangiz #{order_id} ({order['product_name']}) rad etildi.\n"
            "Savol yoki to'lovni qaytarish bo'yicha «📞 Qo'llab-quvvatlash» orqali yozing.",
        )
    except Exception:
        logger.debug("foydalanuvchiga rad xabari yuborilmadi", exc_info=True)
    await safe_edit(call.message, f"❌ <b>Buyurtma #{order_id} rad etildi.</b>")


# ---- karta sozlamalari ----
def card_settings_text() -> str:
    return (
        "💳 <b>Karta sozlamalari</b>\n\n"
        f"🏦 Bank: {db.get_setting('card_bank', config.DEFAULT_CARD_BANK)}\n"
        f"💳 Raqam: <code>{format_card(db.get_setting('card_number', config.DEFAULT_CARD_NUMBER))}</code>\n"
        f"👤 Ism: {db.get_setting('card_holder', config.DEFAULT_CARD_HOLDER)}\n\n"
        "O'zgartirish uchun tugmani bosing:"
    )


def card_settings_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="💳 Karta raqamini o'zgartirish", callback_data="adm:cardnum")],
        [InlineKeyboardButton(text="👤 Ismni o'zgartirish", callback_data="adm:cardholder")],
        [InlineKeyboardButton(text="🏦 Bankni o'zgartirish", callback_data="adm:cardbank")],
        [InlineKeyboardButton(text="⬅️ Admin Panel", callback_data="adm:main")],
    ])


@dp.callback_query(F.data == "adm:card")
async def cb_admin_card(call: CallbackQuery):
    if not is_admin(call.from_user.id):
        await call.answer("⛔ Faqat admin", show_alert=True)
        return
    await call.answer()
    await safe_edit(call.message, card_settings_text(), card_settings_kb())


@dp.callback_query(F.data == "adm:cardnum")
async def cb_admin_cardnum(call: CallbackQuery, state: FSMContext):
    if not is_admin(call.from_user.id):
        await call.answer("⛔ Faqat admin", show_alert=True)
        return
    await call.answer()
    await state.set_state(AdminStates.waiting_card_number)
    await call.message.answer("💳 Yangi karta raqamini yozib yuboring (masalan: 4916 9903 7533 0476):")


@dp.callback_query(F.data == "adm:cardholder")
async def cb_admin_cardholder(call: CallbackQuery, state: FSMContext):
    if not is_admin(call.from_user.id):
        await call.answer("⛔ Faqat admin", show_alert=True)
        return
    await call.answer()
    await state.set_state(AdminStates.waiting_card_holder)
    await call.message.answer("👤 Karta egasining ismini yozib yuboring:")


@dp.callback_query(F.data == "adm:cardbank")
async def cb_admin_cardbank(call: CallbackQuery, state: FSMContext):
    if not is_admin(call.from_user.id):
        await call.answer("⛔ Faqat admin", show_alert=True)
        return
    await call.answer()
    await state.set_state(AdminStates.waiting_card_bank)
    await call.message.answer("🏦 Bank nomini yozib yuboring (masalan: Uzum Visa):")


@dp.message(AdminStates.waiting_card_number)
async def got_card_number(message: Message, state: FSMContext):
    if not is_admin(message.from_user.id):
        await state.clear()
        return
    digits = re.sub(r"\D", "", message.text or "")
    if len(digits) < 12:
        await message.answer("⚠️ Karta raqami noto'g'ri. Qayta yozing:")
        return
    db.set_setting("card_number", format_card(digits))
    await state.clear()
    await message.answer("✅ Karta raqami yangilandi.\n\n" + card_settings_text(),
                         reply_markup=card_settings_kb())


@dp.message(AdminStates.waiting_card_holder)
async def got_card_holder(message: Message, state: FSMContext):
    if not is_admin(message.from_user.id):
        await state.clear()
        return
    text = (message.text or "").strip()
    if len(text) < 2:
        return
    db.set_setting("card_holder", text)
    await state.clear()
    await message.answer("✅ Karta egasi yangilandi.\n\n" + card_settings_text(),
                         reply_markup=card_settings_kb())


@dp.message(AdminStates.waiting_card_bank)
async def got_card_bank(message: Message, state: FSMContext):
    if not is_admin(message.from_user.id):
        await state.clear()
        return
    text = (message.text or "").strip()
    if len(text) < 2:
        return
    db.set_setting("card_bank", text)
    await state.clear()
    await message.answer("✅ Bank nomi yangilandi.\n\n" + card_settings_text(),
                         reply_markup=card_settings_kb())


# ---- narxlar ----
def admin_categories_kb(prefix: str) -> InlineKeyboardMarkup:
    rows = []
    cats = list(db.CATEGORIES.items())
    for i in range(0, len(cats), 2):
        row = [InlineKeyboardButton(text=label, callback_data=f"{prefix}:{key}:0")
               for key, label in cats[i:i + 2]]
        rows.append(row)
    rows.append([InlineKeyboardButton(text="⬅️ Admin Panel", callback_data="adm:main")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


@dp.callback_query(F.data == "adm:prices")
async def cb_admin_prices(call: CallbackQuery):
    if not is_admin(call.from_user.id):
        await call.answer("⛔ Faqat admin", show_alert=True)
        return
    await call.answer()
    await safe_edit(call.message, "💰 <b>Narxni o'zgartirish uchun kategoriyani tanlang:</b>",
                    admin_categories_kb("adm:pricecat"))


@dp.callback_query(F.data.startswith("adm:pricecat:"))
async def cb_admin_pricecat(call: CallbackQuery):
    if not is_admin(call.from_user.id):
        await call.answer("⛔ Faqat admin", show_alert=True)
        return
    await call.answer()
    _, _, category, page = call.data.split(":")
    page = int(page)
    products = db.list_products(category)
    total_pages = max(1, math.ceil(len(products) / PAGE_SIZE))
    chunk = products[page * PAGE_SIZE:(page + 1) * PAGE_SIZE]
    rows = []
    for p in chunk:
        rows.append([InlineKeyboardButton(
            text=f"{p['name']} • {money(p['price'])}",
            callback_data=f"adm:price:{p['id']}",
        )])
    nav = []
    if page > 0:
        nav.append(InlineKeyboardButton(text="◀️", callback_data=f"adm:pricecat:{category}:{page - 1}"))
    if page < total_pages - 1:
        nav.append(InlineKeyboardButton(text="▶️", callback_data=f"adm:pricecat:{category}:{page + 1}"))
    if nav:
        rows.append(nav)
    rows.append([InlineKeyboardButton(text="⬅️ Kategoriyalar", callback_data="adm:prices")])
    await safe_edit(call.message,
                    f"💰 {db.CATEGORIES.get(category, '')} — yangi narx berish uchun mahsulotni bosing:",
                    InlineKeyboardMarkup(inline_keyboard=rows))


@dp.callback_query(F.data.startswith("adm:price:"))
async def cb_admin_price(call: CallbackQuery, state: FSMContext):
    if not is_admin(call.from_user.id):
        await call.answer("⛔ Faqat admin", show_alert=True)
        return
    await call.answer()
    product_id = call.data.split(":", 2)[2]
    product = db.get_product(product_id)
    if not product:
        return
    await state.set_state(AdminStates.waiting_new_price)
    await state.update_data(edit_product_id=product_id)
    await call.message.answer(
        f"💰 <b>{product['name']}</b>\nHozirgi narx: {money(product['price'])}\n"
        "Yangi narxni so'mda yozib yuboring (masalan: 15000):"
    )


@dp.message(AdminStates.waiting_new_price)
async def got_new_price(message: Message, state: FSMContext):
    if not is_admin(message.from_user.id):
        await state.clear()
        return
    price = int(re.sub(r"\D", "", message.text or "") or 0)
    if price <= 0:
        await message.answer("⚠️ Narxni to'g'ri yozing (faqat raqam, masalan: 15000):")
        return
    data = await state.get_data()
    product = db.get_product(data.get("edit_product_id", ""))
    if product:
        db.set_product_price(product["id"], price)
    await state.clear()
    await message.answer(
        f"✅ <b>{product['name'] if product else ''}</b> narxi <b>{money(price)}</b> ga o'zgartirildi.\n"
        "Yangi narxni shu yerdan davom ettirishingiz mumkin:",
        reply_markup=admin_main_kb(),
    )


# ---- chegirmalar ----
@dp.callback_query(F.data == "adm:discounts")
async def cb_admin_discounts(call: CallbackQuery):
    if not is_admin(call.from_user.id):
        await call.answer("⛔ Faqat admin", show_alert=True)
        return
    await call.answer()
    rows = []
    for key, label in db.CATEGORIES.items():
        disc = db.get_discount(key)
        rows.append([InlineKeyboardButton(
            text=f"{label} — {disc}% chegirma",
            callback_data=f"adm:disc:{key}",
        )])
    rows.append([InlineKeyboardButton(text="⬅️ Admin Panel", callback_data="adm:main")])
    await safe_edit(call.message, "🏷 <b>Kategoriya chegirmasini o'zgartirish uchun tanlang:</b>",
                    InlineKeyboardMarkup(inline_keyboard=rows))


@dp.callback_query(F.data.startswith("adm:disc:"))
async def cb_admin_disc(call: CallbackQuery, state: FSMContext):
    if not is_admin(call.from_user.id):
        await call.answer("⛔ Faqat admin", show_alert=True)
        return
    await call.answer()
    category = call.data.split(":")[2]
    await state.set_state(AdminStates.waiting_discount)
    await state.update_data(discount_category=category)
    await call.message.answer(
        f"🏷 {db.CATEGORIES.get(category, '')}\nHozirgi chegirma: {db.get_discount(category)}%\n"
        "Yangi foizni yozing (0–90, masalan: 15):"
    )


@dp.message(AdminStates.waiting_discount)
async def got_discount(message: Message, state: FSMContext):
    if not is_admin(message.from_user.id):
        await state.clear()
        return
    try:
        value = int(re.sub(r"\D", "", message.text or "") or -1)
    except ValueError:
        value = -1
    if not (0 <= value <= 90):
        await message.answer("⚠️ Foizni 0 dan 90 gacha yozing:")
        return
    data = await state.get_data()
    category = data.get("discount_category", "")
    db.set_setting(f"discount_{category}", str(value))
    await state.clear()
    await message.answer(
        f"✅ {db.CATEGORIES.get(category, '')} chegirmasi <b>{value}%</b> qilib qo'yildi.",
        reply_markup=admin_main_kb(),
    )


# ---- promo-kodlar ----
def promos_text() -> str:
    promos = db.list_promos()
    if not promos:
        return "🎟 Hozircha promo-kodlar yo'q."
    lines = ["🎟 <b>Promo-kodlar:</b>\n"]
    for p in promos:
        limit = "cheksiz" if int(p["uses_left"]) < 0 else str(p["uses_left"])
        lines.append(f"• <code>{p['code']}</code> — {p['percent']}% (qoldi: {limit})")
    return "\n".join(lines)


def promos_kb() -> InlineKeyboardMarkup:
    rows = [[InlineKeyboardButton(text="➕ Yangi promo-kod yaratish", callback_data="adm:promocreate")]]
    for p in db.list_promos():
        rows.append([InlineKeyboardButton(text=f"🗑 O'chirish: {p['code']}",
                                          callback_data=f"adm:promodel:{p['code']}")])
    rows.append([InlineKeyboardButton(text="⬅️ Admin Panel", callback_data="adm:main")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


@dp.callback_query(F.data == "adm:promos")
async def cb_admin_promos(call: CallbackQuery):
    if not is_admin(call.from_user.id):
        await call.answer("⛔ Faqat admin", show_alert=True)
        return
    await call.answer()
    await safe_edit(call.message, promos_text(), promos_kb())


@dp.callback_query(F.data == "adm:promocreate")
async def cb_admin_promocreate(call: CallbackQuery, state: FSMContext):
    if not is_admin(call.from_user.id):
        await call.answer("⛔ Faqat admin", show_alert=True)
        return
    await call.answer()
    await state.set_state(AdminStates.waiting_promo_create)
    await call.message.answer(
        "🎟 Promo-kodni quyidagi formatda yozing:\n"
        "<code>KOD:FOIZ:SONI</code>\n"
        "Masalan: <code>XXLORIX20:20:10</code> — 20% chegirma, 10 marta ishlatiladi.\n"
        "SONI ixtiyoriy (yozmasangiz cheksiz bo'ladi)."
    )


@dp.message(AdminStates.waiting_promo_create)
async def got_promo_create(message: Message, state: FSMContext):
    if not is_admin(message.from_user.id):
        await state.clear()
        return
    raw = (message.text or "").strip()
    parts = [p.strip() for p in raw.replace(";", ":").split(":") if p.strip() != ""]
    try:
        code = parts[0].upper()
        percent = int(parts[1])
        uses = int(parts[2]) if len(parts) > 2 else -1
        assert re.fullmatch(r"[A-Z0-9_-]{3,20}", code)
        assert 1 <= percent <= 90 and uses != 0
    except Exception:
        await message.answer("⚠️ Format noto'g'ri. Masalan: <code>XXLORIX20:20:10</code>")
        return
    db.create_promo(code, percent, uses)
    await state.clear()
    await message.answer(f"✅ Promo-kod yaratildi: <code>{code}</code> — {percent}%",
                         reply_markup=admin_main_kb())


@dp.callback_query(F.data.startswith("adm:promodel:"))
async def cb_admin_promodel(call: CallbackQuery):
    if not is_admin(call.from_user.id):
        await call.answer("⛔ Faqat admin", show_alert=True)
        return
    await call.answer()
    db.delete_promo(call.data.split(":", 2)[2])
    await safe_edit(call.message, promos_text(), promos_kb())


# ---- broadcast ----
@dp.callback_query(F.data == "adm:broadcast")
async def cb_admin_broadcast(call: CallbackQuery, state: FSMContext):
    if not is_admin(call.from_user.id):
        await call.answer("⛔ Faqat admin", show_alert=True)
        return
    await call.answer()
    await state.set_state(AdminStates.waiting_broadcast)
    users_count = len(db.all_user_ids())
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="❌ Bekor qilish", callback_data="adm:main")]
    ])
    await call.message.answer(
        f"📢 <b>Xabar yuborish</b> (bazada {users_count} ta foydalanuvchi)\n\n"
        "Yubormoqchi bo'lgan matnni yoki rasm+matnni hozir yuboring — "
        "u barcha foydalanuvchilarga ketadi.",
        reply_markup=kb,
    )


@dp.message(AdminStates.waiting_broadcast)
async def got_broadcast(message: Message, state: FSMContext):
    if not is_admin(message.from_user.id):
        await state.clear()
        return
    await state.clear()
    user_ids = [uid for uid in db.all_user_ids() if uid != config.ADMIN_ID]
    ok = fail = 0
    for uid in user_ids:
        try:
            if message.photo:
                await message.bot.send_photo(uid, message.photo[-1].file_id,
                                             caption=message.caption)
            elif message.text:
                await message.bot.send_message(uid, message.html_text)
            else:
                continue
            ok += 1
        except Exception:
            fail += 1
    await message.answer(
        f"📢 Yuborish yakunlandi:\n✅ Yetib bordi: {ok}\n❌ Yuborilmadi (botni bloklagan): {fail}",
        reply_markup=admin_main_kb(),
    )


# ---- qo'llab-quvvatlash matni ----
@dp.callback_query(F.data == "adm:support")
async def cb_admin_support(call: CallbackQuery, state: FSMContext):
    if not is_admin(call.from_user.id):
        await call.answer("⛔ Faqat admin", show_alert=True)
        return
    await call.answer()
    await state.set_state(AdminStates.waiting_support)
    current = db.get_setting("support_contact", "")
    await call.message.answer(
        f"📞 Hozirgi qo'llab-quvvatlash: <b>{current or '(admin profil havolasi)'}</b>\n\n"
        "Yangi matnni yozib yuboring. Masalan: <code>@support_username</code> "
        "yoki «Savol bo'lsa adminimizga yozing: @username».\n"
        "Bo'sh qoldirish uchun «-» yozing."
    )


@dp.message(AdminStates.waiting_support)
async def got_support(message: Message, state: FSMContext):
    if not is_admin(message.from_user.id):
        await state.clear()
        return
    text = (message.text or "").strip()
    db.set_setting("support_contact", "" if text == "-" else text)
    await state.clear()
    await message.answer("✅ Qo'llab-quvvatlash matni yangilandi.", reply_markup=admin_main_kb())


# ================================================================ PASTKI MENYU (reply keyboard)
@dp.message(F.text == BTN_SHOP)
async def menu_shop(message: Message, state: FSMContext):
    await state.clear()
    db.upsert_user(message.from_user.id, message.from_user.username,
                   message.from_user.first_name)
    await message.answer("🛒 <b>Kategoriyani tanlang:</b>", reply_markup=shop_menu_kb())


@dp.message(F.text == BTN_ORDERS)
async def menu_orders(message: Message):
    db.upsert_user(message.from_user.id, message.from_user.username,
                   message.from_user.first_name)
    orders = db.user_orders(message.from_user.id)
    if not orders:
        await message.answer("📦 Sizda hali buyurtmalar yo'q.\n🛒 Xarid qilish uchun «Do'kon»ni bosing.")
        return
    lines = ["📦 <b>Buyurtmalaringiz:</b>\n"]
    rows = []
    for o in orders:
        status = STATUS_TEXT.get(o["status"], o["status"])
        lines.append(
            f"#{o['id']} • {o['product_name']} • {money(o['price_final'])}\n   {status}"
        )
        if o["status"] == "awaiting_payment":
            rows.append([InlineKeyboardButton(text=f"💳 To'lash #{o['id']}",
                                              callback_data=f"pay:show:{o['id']}")])
        elif o["status"] == "awaiting_data":
            rows.append([InlineKeyboardButton(text=f"📝 Ma'lumot yuborish #{o['id']}",
                                              callback_data=f"data:resume:{o['id']}")])
    kb = InlineKeyboardMarkup(inline_keyboard=rows) if rows else None
    await message.answer("\n".join(lines), reply_markup=kb)


@dp.callback_query(F.data.startswith("pay:show:"))
async def cb_pay_show(call: CallbackQuery, state: FSMContext):
    """To'lov kutilayotgan eski buyurtmani qayta ochish."""
    await call.answer()
    order_id = int(call.data.split(":")[2])
    order = db.get_order(order_id)
    if not order or order["user_id"] != call.from_user.id:
        await call.answer("Buyurtma topilmadi", show_alert=True)
        return
    if order["status"] != "awaiting_payment":
        await call.answer("Bu buyurtma bo'yicha to'lov bosqichi yopilgan", show_alert=True)
        return
    await state.clear()
    await state.update_data(order_id=order_id, delivery={}, promo_counted=False)
    await state.set_state(OrderStates.waiting_payment)
    await call.message.answer(payment_text(order), reply_markup=payment_kb(order_id))


@dp.callback_query(F.data.startswith("data:resume:"))
async def cb_data_resume(call: CallbackQuery, state: FSMContext):
    """Ma'lumot kiritilishi yarim qolgan buyurtmani davom ettirish."""
    await call.answer()
    order_id = int(call.data.split(":")[2])
    order = db.get_order(order_id)
    if not order or order["user_id"] != call.from_user.id:
        await call.answer("Buyurtma topilmadi", show_alert=True)
        return
    if order["status"] != "awaiting_data":
        await call.answer("Bu buyurtma bo'yicha ma'lumot bosqichi yopilgan", show_alert=True)
        return
    await state.clear()
    await state.update_data(promo_counted=True)
    await start_delivery(call.message, state, order_id, order["category"])


@dp.message(F.text == BTN_SUPPORT)
async def menu_support(message: Message):
    support = db.get_setting("support_contact", "")
    if support:
        await message.answer(f"📞 <b>Qo'llab-quvvatlash</b>\n\n{support}")
    else:
        kb = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="👑 Admin bilan bog'lanish",
                                  url=f"tg://user?id={config.ADMIN_ID}")]
        ])
        await message.answer(
            "📞 Savollaringiz bo'lsa admin bilan bog'laning.\n"
            "Buyurtma raqamingizni (#ID) yozib yuborishni unutmang.",
            reply_markup=kb,
        )


@dp.message(F.text == BTN_INFO)
async def menu_info(message: Message):
    await message.answer(
        "ℹ️ <b>XXLORIX STORE — ma'lumot</b>\n\n"
        "⭐️ Telegram Stars / Premium — telefon yoki @username orqali\n"
        "🧱 Robux / 🎖Roblox Plus — Roblox login orqali\n"
        "🎮 PUBG UC / Prime / Pass — PUBG ID orqali\n\n"
        "💳 <b>To'lov:</b> Uzum kartaga o'tkazma. Chek rasmini yuborsangiz "
        "admin tasdiqlaydi; cheksiz ham davom etishingiz mumkin, unda admin "
        "kartani tekshiradi.\n"
        "🚀 <b>Yetkazish:</b> to'lovdan so'ng ma'lumotlarni botga yozasiz, "
        "admin bir necha daqiqada yetkazadi.\n"
        "🔐 Robux uchun parol so'raladi — buyurtma bajarilgach parol o'chiriladi, "
        "keyin uni almashtirishni tavsiya qilamiz."
    )


@dp.message(F.text == BTN_ADMIN)
async def menu_admin(message: Message, state: FSMContext):
    if not is_admin(message.from_user.id):
        return
    await show_admin_panel(message, state)


@dp.message(F.text)
async def fallback(message: Message):
    await message.answer(
        "🤔 Bu buyruqni tushunmadim. Pastdagi menyudan foydalaning: "
        "«🛒 Do'kon», «📦 Buyurtmalarim», «📞 Qo'llab-quvvatlash».",
        reply_markup=main_menu_kb(message.from_user.id),
    )


# ---------------------------------------------------------------- start
async def main():
    if not config.BOT_TOKEN:
        raise SystemExit("❌ BOT_TOKEN topilmadi! .env faylini tekshiring.")
    db.init_db()
    me = await bot.get_me()
    logger.info("Bot ishga tushdi: @%s (id=%s)", me.username, me.id)
    try:
        await bot.set_my_commands([
            BotCommand(command="start", description="🏠 Bosh menyu"),
            BotCommand(command="shop", description="🛒 Do'kon"),
            BotCommand(command="admin", description="👑 Admin panel"),
            BotCommand(command="cancel", description="❌ Bekor qilish"),
        ])
    except Exception:
        logger.debug("set_my_commands failed", exc_info=True)
    await bot.delete_webhook(drop_pending_updates=False)

    # Render (va boshqa web-xizmatlar) PORT beradi: health-server ochamiz,
    # bot polling'i esa o'sha jarayonda davom etadi.
    port = os.getenv("PORT")
    runner = None
    if port:
        from aiohttp import web

        async def health(_request):
            return web.Response(text="XXLORIX STORE BOT ishlayapti ✅")

        app = web.Application()
        app.router.add_get("/", health)
        app.router.add_get("/health", health)
        runner = web.AppRunner(app)
        await runner.setup()
        await web.TCPSite(runner, "0.0.0.0", int(port)).start()
        logger.info("Health server PORT=%s da ochildi", port)

    try:
        await dp.start_polling(bot)
    finally:
        if runner is not None:
            await runner.cleanup()


if __name__ == "__main__":
    asyncio.run(main())
