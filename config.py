# -*- coding: utf-8 -*-
"""Bot sozlamalari: .env faylidan o'qiladi, bo'lmasa standart qiymatlar."""
import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent


def _load_env_file(path: Path) -> None:
    if not path.exists():
        return
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        os.environ.setdefault(key, value)


_load_env_file(BASE_DIR / ".env")

BOT_TOKEN = os.getenv("BOT_TOKEN", "").strip()
ADMIN_ID = int(os.getenv("ADMIN_ID", "8745855956"))

# Standart karta (admin paneldan o'zgartirish mumkin)
DEFAULT_CARD_NUMBER = os.getenv("CARD_NUMBER", "4916 9903 7533 0476")
DEFAULT_CARD_HOLDER = os.getenv("CARD_HOLDER", "M.A")
DEFAULT_CARD_BANK = os.getenv("CARD_BANK", "Uzum Visa")
DEFAULT_SUPPORT = os.getenv("SUPPORT_CONTACT", "")
DATABASE_PATH = str(BASE_DIR / "shop.db")
