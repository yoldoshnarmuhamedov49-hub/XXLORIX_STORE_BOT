# -*- coding: utf-8 -*-
"""SQLite baza: foydalanuvchilar, mahsulotlar (narxlar), buyurtmalar, promo-kodlar."""
import json
import sqlite3
from datetime import datetime

import config


def _now() -> str:
    return datetime.now().strftime("%Y-%m-%d %H:%M")


# ---------------------------------------------------------------- narxlar
# (id, kategoriya, nomi, narx UZS)
SEED_PRODUCTS = [
    # --- Robux ---
    ("robux_40", "robux", "40 Robux", 8000),
    ("robux_80", "robux", "80 Robux", 14000),
    ("robux_120", "robux", "120 Robux", 22000),
    ("robux_160", "robux", "160 Robux", 28000),
    ("robux_200", "robux", "200 Robux", 36000),
    ("robux_240", "robux", "240 Robux", 42000),
    ("robux_280", "robux", "280 Robux", 50000),
    ("robux_320", "robux", "320 Robux", 57000),
    ("robux_360", "robux", "360 Robux", 64000),
    ("robux_500", "robux", "500 Robux", 66000),
    ("robux_540", "robux", "540 Robux", 74000),
    ("robux_580", "robux", "580 Robux", 80000),
    ("robux_620", "robux", "620 Robux", 88000),
    ("robux_660", "robux", "660 Robux", 95000),
    ("robux_700", "robux", "700 Robux", 101000),
    ("robux_740", "robux", "740 Robux", 108000),
    ("robux_780", "robux", "780 Robux", 115000),
    ("robux_1000", "robux", "1000 Robux", 133000),
    # --- Roblox Plus ---
    ("plus_main", "plus", "Roblox Plus", 66000),
    ("plus_500", "plus", "Plus — 500 Robux", 120000),
    # --- PUBG UC ---
    ("uc_60", "uc", "60 UC", 15000),
    ("uc_120", "uc", "120 UC", 27000),
    ("uc_180", "uc", "180 UC", 40000),
    ("uc_325", "uc", "325 UC", 65000),
    ("uc_385", "uc", "385 UC", 77000),
    ("uc_445", "uc", "445 UC", 90000),
    ("uc_660", "uc", "660 UC", 130000),
    ("uc_720", "uc", "720 UC", 140000),
    ("uc_985", "uc", "985 UC", 190000),
    ("uc_1320", "uc", "1320 UC", 250000),
    ("uc_1800", "uc", "1800 UC", 320000),
    ("uc_2125", "uc", "2125 UC", 370000),
    ("uc_2460", "uc", "2460 UC", 420000),
    ("uc_3850", "uc", "3850 UC", 650000),
    ("uc_5650", "uc", "5650 UC", 900000),
    ("uc_8100", "uc", "8100 UC", 1280000),
    ("uc_11950", "uc", "11950 UC", 1850000),
    ("uc_16200", "uc", "16200 UC", 2450000),
    # --- PUBG Prime / Royale Pass ---
    ("pubg_prime", "pubg_pass", "Prime — 1 oy", 16000),
    ("pubg_prime_plus", "pubg_pass", "Prime Plus — 1 oy", 130000),
    ("pubg_elite_50", "pubg_pass", "Elite Pass LV 1–50", 85000),
    ("pubg_elite_100", "pubg_pass", "Elite Pass LV 1–100", 160000),
    ("pubg_elite_plus", "pubg_pass", "Elite Pass Plus", 380000),
    # --- Telegram Stars ---
    ("stars_50", "stars", "50 Stars", 13000),
    ("stars_75", "stars", "75 Stars", 18000),
    ("stars_100", "stars", "100 Stars", 24000),
    ("stars_150", "stars", "150 Stars", 39000),
    ("stars_175", "stars", "175 Stars", 44000),
    ("stars_200", "stars", "200 Stars", 48000),
    ("stars_250", "stars", "250 Stars", 64000),
    ("stars_300", "stars", "300 Stars", 76000),
    ("stars_350", "stars", "350 Stars", 92000),
    ("stars_400", "stars", "400 Stars", 109000),
    ("stars_450", "stars", "450 Stars", 126000),
    ("stars_500", "stars", "500 Stars", 143000),
    # --- Telegram Premium ---
    ("premium_1", "premium", "Premium — 1 oy", 49000),
    ("premium_3", "premium", "Premium — 3 oy", 179000),
    ("premium_6", "premium", "Premium — 6 oy", 239000),
    ("premium_12", "premium", "Premium — 12 oy", 300000),
]

CATEGORIES = {
    "stars": "⭐️ Telegram Stars",
    "premium": "👑 Telegram Premium",
    "robux": "🧱 Robux",
    "plus": "🎖 Roblox Plus",
    "uc": "🎮 PUBG UC",
    "pubg_pass": "🎫 Prime / Royale Pass",
}

DEFAULT_SETTINGS = {
    "card_number": config.DEFAULT_CARD_NUMBER,
    "card_holder": config.DEFAULT_CARD_HOLDER,
    "card_bank": config.DEFAULT_CARD_BANK,
    "support_contact": config.DEFAULT_SUPPORT,
}


def connect() -> sqlite3.Connection:
    conn = sqlite3.connect(config.DATABASE_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    conn = connect()
    conn.executescript(
        """
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY,
            username TEXT,
            first_name TEXT,
            created_at TEXT,
            last_seen TEXT
        );
        CREATE TABLE IF NOT EXISTS products (
            id TEXT PRIMARY KEY,
            category TEXT NOT NULL,
            name TEXT NOT NULL,
            price INTEGER NOT NULL,
            sort_order INTEGER DEFAULT 0,
            active INTEGER DEFAULT 1
        );
        CREATE TABLE IF NOT EXISTS settings (
            key TEXT PRIMARY KEY,
            value TEXT
        );
        CREATE TABLE IF NOT EXISTS promos (
            code TEXT PRIMARY KEY,
            percent INTEGER NOT NULL,
            uses_left INTEGER DEFAULT -1,
            active INTEGER DEFAULT 1
        );
        CREATE TABLE IF NOT EXISTS orders (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            username TEXT,
            category TEXT,
            product_id TEXT,
            product_name TEXT,
            price_original INTEGER,
            price_final INTEGER,
            discount_percent INTEGER DEFAULT 0,
            promo_code TEXT,
            promo_percent INTEGER DEFAULT 0,
            payment_method TEXT,
            receipt_file_id TEXT,
            delivery_data TEXT,
            status TEXT DEFAULT 'awaiting_payment',
            created_at TEXT,
            updated_at TEXT
        );
        """
    )
    for i, (pid, cat, name, price) in enumerate(SEED_PRODUCTS):
        conn.execute(
            "INSERT OR IGNORE INTO products (id, category, name, price, sort_order)"
            " VALUES (?, ?, ?, ?, ?)",
            (pid, cat, name, price, i),
        )
    for key, value in DEFAULT_SETTINGS.items():
        conn.execute(
            "INSERT OR IGNORE INTO settings (key, value) VALUES (?, ?)", (key, value)
        )
    conn.commit()
    conn.close()


# ---------------------------------------------------------------- users
def upsert_user(user_id: int, username: str | None, first_name: str | None) -> None:
    conn = connect()
    conn.execute(
        "INSERT INTO users (id, username, first_name, created_at, last_seen)"
        " VALUES (?, ?, ?, ?, ?)"
        " ON CONFLICT(id) DO UPDATE SET username=excluded.username,"
        " first_name=excluded.first_name, last_seen=excluded.last_seen",
        (user_id, username, first_name, _now(), _now()),
    )
    conn.commit()
    conn.close()


def all_user_ids() -> list[int]:
    conn = connect()
    rows = conn.execute("SELECT id FROM users").fetchall()
    conn.close()
    return [r["id"] for r in rows]


# ---------------------------------------------------------------- settings
def get_setting(key: str, default: str = "") -> str:
    conn = connect()
    row = conn.execute("SELECT value FROM settings WHERE key=?", (key,)).fetchone()
    conn.close()
    return (row["value"] or default) if row else default


def set_setting(key: str, value: str) -> None:
    conn = connect()
    conn.execute(
        "INSERT INTO settings (key, value) VALUES (?, ?)"
        " ON CONFLICT(key) DO UPDATE SET value=excluded.value",
        (key, value),
    )
    conn.commit()
    conn.close()


def get_discount(category: str) -> int:
    try:
        return int(get_setting(f"discount_{category}", "0") or 0)
    except ValueError:
        return 0


# ---------------------------------------------------------------- products
def list_products(category: str) -> list[sqlite3.Row]:
    conn = connect()
    rows = conn.execute(
        "SELECT * FROM products WHERE category=? AND active=1 ORDER BY sort_order",
        (category,),
    ).fetchall()
    conn.close()
    return rows


def get_product(product_id: str):
    conn = connect()
    row = conn.execute("SELECT * FROM products WHERE id=?", (product_id,)).fetchone()
    conn.close()
    return row


def set_product_price(product_id: str, price: int) -> None:
    conn = connect()
    conn.execute("UPDATE products SET price=? WHERE id=?", (price, product_id))
    conn.commit()
    conn.close()


# ---------------------------------------------------------------- promos
def get_promo(code: str):
    conn = connect()
    row = conn.execute(
        "SELECT * FROM promos WHERE code=? AND active=1", (code.upper().strip(),)
    ).fetchone()
    conn.close()
    return row


def create_promo(code: str, percent: int, uses_left: int) -> None:
    conn = connect()
    conn.execute(
        "INSERT INTO promos (code, percent, uses_left, active) VALUES (?, ?, ?, 1)"
        " ON CONFLICT(code) DO UPDATE SET percent=excluded.percent,"
        " uses_left=excluded.uses_left, active=1",
        (code.upper().strip(), percent, uses_left),
    )
    conn.commit()
    conn.close()


def list_promos() -> list[sqlite3.Row]:
    conn = connect()
    rows = conn.execute("SELECT * FROM promos ORDER BY code").fetchall()
    conn.close()
    return rows


def delete_promo(code: str) -> None:
    conn = connect()
    conn.execute("DELETE FROM promos WHERE code=?", (code.upper().strip(),))
    conn.commit()
    conn.close()


def use_promo(code: str) -> None:
    conn = connect()
    conn.execute(
        "UPDATE promos SET uses_left = uses_left - 1"
        " WHERE code=? AND uses_left > 0",
        (code.upper().strip(),),
    )
    conn.commit()
    conn.close()


# ---------------------------------------------------------------- orders
def create_order(
    user_id: int,
    username: str | None,
    category: str,
    product_id: str,
    product_name: str,
    price_original: int,
    price_final: int,
    discount_percent: int,
    promo_code: str | None,
    promo_percent: int,
) -> int:
    conn = connect()
    cur = conn.execute(
        "INSERT INTO orders (user_id, username, category, product_id, product_name,"
        " price_original, price_final, discount_percent, promo_code, promo_percent,"
        " status, created_at, updated_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?,"
        " 'awaiting_payment', ?, ?)",
        (
            user_id, username, category, product_id, product_name, price_original,
            price_final, discount_percent, promo_code, promo_percent, _now(), _now(),
        ),
    )
    conn.commit()
    order_id = cur.lastrowid
    conn.close()
    return order_id


def update_order(order_id: int, **fields) -> None:
    if not fields:
        return
    fields["updated_at"] = _now()
    if "delivery_data" in fields and isinstance(fields["delivery_data"], dict):
        fields["delivery_data"] = json.dumps(fields["delivery_data"], ensure_ascii=False)
    keys = ", ".join(f"{k}=?" for k in fields)
    conn = connect()
    conn.execute(f"UPDATE orders SET {keys} WHERE id=?", (*fields.values(), order_id))
    conn.commit()
    conn.close()


def get_order(order_id: int):
    conn = connect()
    row = conn.execute("SELECT * FROM orders WHERE id=?", (order_id,)).fetchone()
    conn.close()
    return row


def user_orders(user_id: int, limit: int = 10) -> list[sqlite3.Row]:
    conn = connect()
    rows = conn.execute(
        "SELECT * FROM orders WHERE user_id=? ORDER BY id DESC LIMIT ?",
        (user_id, limit),
    ).fetchall()
    conn.close()
    return rows


def pending_orders(limit: int = 20) -> list[sqlite3.Row]:
    conn = connect()
    rows = conn.execute(
        "SELECT * FROM orders WHERE status='pending_admin' ORDER BY id LIMIT ?",
        (limit,),
    ).fetchall()
    conn.close()
    return rows


def wipe_password(order_id: int) -> None:
    """Buyurtma yakunlangach parolni bazadan o'chirish."""
    row = get_order(order_id)
    if not row or not row["delivery_data"]:
        return
    try:
        data = json.loads(row["delivery_data"])
    except (ValueError, TypeError):
        return
    if "password" in data:
        data["password"] = "***o'chirilgan***"
        update_order(order_id, delivery_data=data)


def stats() -> dict:
    conn = connect()
    def one(q):
        r = conn.execute(q).fetchone()
        return r[0] if r else 0
    data = {
        "users": one("SELECT COUNT(*) FROM users"),
        "orders_total": one("SELECT COUNT(*) FROM orders"),
        "orders_done": one("SELECT COUNT(*) FROM orders WHERE status='completed'"),
        "orders_pending": one("SELECT COUNT(*) FROM orders WHERE status='pending_admin'"),
        "revenue": one("SELECT COALESCE(SUM(price_final),0) FROM orders WHERE status='completed'") or 0,
    }
    conn.close()
    return data
