from pyrogram import Client, filters, enums
from pyrogram.types import InlineKeyboardButton as IB, InlineKeyboardMarkup as IM
from client import app
from config import ADMINS
from database import DEFAULTS, cfg, set_cfg
from helpers.utils import sc, btn, safe, send_page
from helpers.panel import panel_kb, stats_text, ADMIN_HELP, home_kb
from helpers.publisher import publish
from helpers.state import state, auto


VERSION = "1.0.0"

ABOUT = sc("<b>About</b>\n\nVersion: {v}\nLibrary: Pyrofork\nLanguage: Python 3.11\nDatabase: MongoDB")

FEATURES = sc("<b>Features</b>\n\n• Single, batch and custom batch links\n• Auto story posting\n"
              "• Force subscribe with join request\n• 1 to 3 step verification\n"
              "• Auto delete and content protection\n• Broadcast, stats, ban, logs")

HELP = sc("<b>Help</b>\n\nOpen a file link, join the channels and verify if asked.")

@Client.on_callback_query()
async def callbacks(_, q):
    uid, d, s = q.from_user.id, q.data, await cfg()
    await q.answer()
    back = [[btn("🔙 Back", "home")]]
    if d in ("about", "features", "help"):
        text = {"about": ABOUT.format(v=VERSION), "features": FEATURES, "help": HELP}[d]
        rows = ([[btn("✨ Features", "features")]] if d == "about" else []) + back
        if d == "about" and s["img_about"]:
            return await send_page(uid, s["img_about"], text, IM(rows))
        return await safe(app.send_message, uid, text, reply_markup=IM(rows))
    if d == "home":
        return await app.send_message(uid, sc("Main menu"), reply_markup=home_kb(uid))
    if uid not in ADMINS:
        return
    if d.startswith("auto:"):
        if d == "auto:yes" and auto.get("confirm"):
            return await publish()
        auto.clear()
        return await q.message.edit_text(sc("Cancelled."))
    if d == "panel":
        return await app.send_message(uid, sc("<b>Admin panel</b>"), reply_markup=panel_kb(s))
    if d == "stats":
        return await app.send_message(uid, await stats_text())
    if d == "cmds":
        return await app.send_message(uid, ADMIN_HELP)
    key = d.split(":", 1)[1]
    if isinstance(DEFAULTS[key], bool) or key in ("steps", "post_limit"):
        new = (s[key] % 3 + 1 if key == "steps" else
               (5 if s[key] == 10 else 10) if key == "post_limit" else not s[key])
        if key == "verify" and new and not (s["short_domain"] and s["short_api"]):
            return await app.send_message(uid, sc("Set shortener domain and API first."))
        await set_cfg(key, new)
        return await q.message.edit_reply_markup(panel_kb({**s, key: new}))
    state[uid] = {"mode": "set", "key": key}
    hint = ("Send a photo" if key.startswith("img_") else
            "Send channel ids separated by space" if key == "fsub" else "Send the new value")
    await app.send_message(uid, sc(hint + ". Send off to clear, or /cancel."))
