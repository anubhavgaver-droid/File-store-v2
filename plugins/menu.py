from html import escape

from pyrogram import Client
from pyrogram.types import InlineKeyboardMarkup as IM

from client import app
from config import ADMINS
from database import cfg, set_cfg
from helpers.utils import sc, btn, safe, send_page
from helpers.panel import render, stories, home_kb
from helpers.publisher import publish
from helpers.state import state, auto
from helpers.verify import shorten, clean_domain
from database import db

VERSION = "1.0.0"

ABOUT = sc("<b>About</b>\n\nVersion: {v}\nLibrary: Pyrofork\nLanguage: Python 3.11\nDatabase: MongoDB")

FEATURES = sc("<b>Features</b>\n\n• Single, batch and custom batch links\n• Auto story posting\n"
              "• Force subscribe with join request\n• 1 to 3 step verification\n"
              "• Auto delete and content protection\n• Broadcast, stats, ban, logs")

HELP = sc("<b>Help</b>\n\nOpen a file link, join the channels and verify if asked.")

@Client.on_callback_query()
async def callbacks(_, q):
    uid, d, s = q.from_user.id, q.data, await cfg()

    async def show(page):
        text, kb = await render(page)
        try:
            await q.message.edit_text(text, reply_markup=kb)
        except Exception as e:
            if "MESSAGE_NOT_MODIFIED" not in str(e):
                await app.send_message(uid, text, reply_markup=kb)

    back = [[btn("🔙 Back", "home")]]
    if d in ("about", "features", "help"):
        await q.answer()
        text = {"about": ABOUT.format(v=VERSION), "features": FEATURES, "help": HELP}[d]
        rows = ([[btn("✨ Features", "features")]] if d == "about" else []) + back
        if d == "about" and s["img_about"]:
            return await send_page(uid, s["img_about"], text, IM(rows))
        return await safe(app.send_message, uid, text, reply_markup=IM(rows))
    if d == "home":
        await q.answer()
        return await app.send_message(uid, sc("Main menu"), reply_markup=home_kb(uid))
    if uid not in ADMINS:
        return await q.answer()
    kind, _, arg = d.partition(":")
    if kind == "g" and arg.startswith("verify") and not s["verify"] and not (
            s["short_domain"] and s["short_api"]):
        return await q.answer(sc("Add domain and API first."), show_alert=True)
    await q.answer()
    if kind == "test":
        host = clean_domain(s["short_domain"])
        try:
            result = await shorten("https://t.me", s)
        except Exception as e:
            result = f"{type(e).__name__}"
        return await app.send_message(uid, f"Domain: <code>{escape(host)}</code>\nResult: {escape(result)}")
    if kind == "auto":
        if arg == "yes" and auto.get("confirm"):
            return await publish()
        auto.clear()
        return await q.message.edit_text(sc("Cancelled."))
    if kind == "p":
        state.pop(uid, None)
        return await show(arg)
    if kind == "g":
        key, page = arg.split(":")
        await set_cfg(key, not s[key])
        return await show(page)
    if kind == "n":
        await set_cfg("steps", int(arg))
        return await show("verify")
    if kind == "l":
        await set_cfg("post_limit", int(arg))
        return await show("story")
    if kind == "df":
        await set_cfg("fsub", [c for c in s["fsub"] if c != int(arg)])
        return await show("fsub")
    if kind == "dt":
        items = await stories()
        if int(arg) < len(items):
            await db.targets.delete_one({"_id": items[int(arg)]["_id"]})
        return await show("story")
    if kind == "e":
        state[uid] = {"mode": "set", "key": arg}
        if arg.startswith("img_"):
            hint = "Send a photo. Send off to remove."
        elif arg in ("fsub_add", "log_channel"):
            hint = "Send the channel id or forward a post from it."
        elif arg == "t_add":
            hint = "Send the story name."
        elif arg == "bc":
            hint = "Send the message to broadcast."
        else:
            hint = "Send the new value. Send off to reset."
        await app.send_message(uid, sc(hint + " /cancel to stop."))
