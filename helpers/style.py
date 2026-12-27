"""Coloured buttons (Kurigram). Falls back to plain buttons if the library has no styles."""
import random

from pyrogram import enums
from pyrogram.types import InlineKeyboardButton as IB

STYLES = getattr(enums, "ButtonStyle", None)
RED = ("❌", "🗑", "🚫", "cancel", "close", "reject", "delete", "remove", ": off", "no")
GREEN = ("✅", "➕", "📂", "📢", "💎", "🔄", "verify", "approve", "join", "done", "yes")


def pick(text):
    t = text.lower()
    if "✅ on" in t:
        return "success"
    if "❌ off" in t or any(t.startswith(w) or (len(w) > 3 and w in t) for w in RED):
        return "danger"
    if any(w in t for w in GREEN):
        return "success"
    return "primary"


def color(name):
    return {"style": getattr(STYLES, name.upper())} if STYLES else {}


def ib(label, style=None, **kw):
    return IB(label, **kw, **color(style or pick(label)))


def random_style():
    return random.choice(("primary", "success", "danger"))
