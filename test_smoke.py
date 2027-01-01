# -*- coding: utf-8 -*-
r"""Tutun testlari: bazani vaqtincha faylda ochib, asosiy funksiyalarni tekshiradi.
Ishga tushirish:  .venv\Scripts\python test_smoke.py"""
import json
import os
import tempfile

import config

# Test bazasi — haqiqiy shop.db ga tegmaydi
_tmp = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
_tmp.close()
config.DATABASE_PATH = _tmp.name
os.unlink(_tmp.name)

import database as db  # noqa: E402

db.init_db()

# --- narxlar seed qilinganmi ---
expected_counts = {"robux": 18, "plus": 2, "uc": 18, "pubg_pass": 5, "stars": 12, "premium": 4}
for cat, count in expected_counts.items():
    got = len(db.list_products(cat))
    assert got == count, f"{cat}: kutilgan {count}, olingan {got}"

assert db.get_product("robux_500")["price"] == 66000
assert db.get_product("robux_40")["price"] == 8000
assert db.get_product("uc_16200")["price"] == 2450000
assert db.get_product("uc_60")["price"] == 15000
assert db.get_product("stars_500")["price"] == 143000
assert db.get_product("premium_12")["price"] == 300000
assert db.get_product("premium_1")["price"] == 49000
assert db.get_product("plus_main")["price"] == 66000
assert db.get_product("plus_500")["price"] == 120000
assert db.get_product("pubg_prime")["price"] == 16000
assert db.get_product("pubg_elite_plus")["price"] == 380000

# --- narxni o'zgartirish ---
db.set_product_price("robux_40", 9000)
assert db.get_product("robux_40")["price"] == 9000

# --- foydalanuvchi va buyurtma hayoti ---
db.upsert_user(111, "ali", "Ali")
assert 111 in db.all_user_ids()

oid = db.create_order(111, "ali", "robux", "robux_40", "40 Robux", 9000, 9000, 0, None, 0)
db.update_order(oid, status="pending_admin",
                delivery_data={"roblox_login": "ali_uz", "password": "secret123",
                               "twofa": "❌ Yo'q"})
order = db.get_order(oid)
data = json.loads(order["delivery_data"])
assert data["password"] == "secret123"
assert len(db.pending_orders()) == 1

db.wipe_password(oid)
order = db.get_order(oid)
data = json.loads(order["delivery_data"])
assert data["password"] == "***o'chirilgan***", data

db.update_order(oid, status="completed")
s = db.stats()
assert s["users"] == 1 and s["orders_done"] == 1 and s["revenue"] == 9000

# --- promo-kod ---
db.create_promo("TEST20", 20, 2)
promo = db.get_promo("test20")
assert promo["percent"] == 20
db.use_promo("TEST20")
assert db.get_promo("TEST20")["uses_left"] == 1
db.delete_promo("TEST20")
assert db.get_promo("TEST20") is None

# --- bot modulidagi hisob-kitoblar (tarmoqqa chiqmasdan import) ---
import bot as bot_module  # noqa: E402

assert bot_module.apply_percent_discount(8000, 50) == 4000
assert bot_module.apply_percent_discount(15000, 10) == 13500
assert bot_module.apply_percent_discount(15000, 0) == 15000
assert bot_module.format_card("4916990375330476") == "4916 9903 7533 0476"
assert bot_module.money(133000) == "133 000 so'm"
assert bot_module.is_admin(8745855956) is True
assert bot_module.is_admin(111) is False

# kategoriya chegirmasi qo'llanishi
db.set_setting("discount_robux", "10")
price, disc = bot_module.final_price(db.get_product("robux_80"))
assert disc == 10 and price == 12600, (price, disc)
db.set_setting("discount_robux", "0")

print("✅ Barcha testlar o'tdi")
