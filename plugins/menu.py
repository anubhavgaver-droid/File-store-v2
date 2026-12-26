from html import escape

from pyrogram import Client
from pyrogram.types import InlineKeyboardMarkup as IM

from config import ADMINS
from database import cfg, set_cfg
from helpers.utils import sc, btn, show, VERSION
from helpers.panel import render, stories, home_kb, home_text, PAGE
from helpers.publisher import publish
from helpers.state import state, auto
from helpers.verify import shorten, clean_domain
from database import db


ABOUT = sc("<b>About</b>\n\nVersion: {v}\nLibrary: Pyrofork\nLanguage: Python 3.11\nDatabase: MongoDB")

FEATURES = sc("<b>Features</b>\n\n• Single, batch and custom batch links\n• Auto story posting\n"
              "• Force subscribe with join request\n• 1 to 3 step verification\n"
              "• Auto delete and content protection\n• Broadcast, stats, ban, logs")

HELP = sc("<b>Help</b>\n\nOpen a file link, join the channels and verify if asked.")

@Client.on_callback_query()
async def callbacks(_, q):
    uid, d, s = q.from_user.id, q.data, await cfg()

    async def page(name):
        text, kb = await render(name)
        await show(q, text, kb)

    if d == "home":
        await q.answer()
        state.pop(uid, None)
        return await show(q, home_text(q.from_user), home_kb(uid), s["img_start"], drop_photo=True)
    if d in ("about", "features", "help"):
        await q.answer()
        text = {"about": ABOUT.format(v=VERSION), "features": FEATURES, "help": HELP}[d]
        rows = [[btn("✨ Features", "features")]] if d == "about" else []
        rows.append([btn("🔙 Back", "about" if d == "features" else "home")])
        image = s["img_about"] if d == "about" else None
        return await show(q, text, IM(rows), image)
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
            result = type(e).__name__
        return await show(q, f"Domain: <code>{escape(host)}</code>\nResult: {escape(result)}",
                          IM([[btn("🔙 Back", "p:verify")]]))
    if kind == "auto":
        if arg == "yes" and auto.get("confirm"):
            return await publish()
        auto.clear()
        return await q.message.edit_text(sc("Cancelled."))
    if kind == "p":
        state.pop(uid, None)
        return await page(arg)
    if kind == "g":
        key, name = arg.split(":")
        await set_cfg(key, not s[key])
        return await page(name)
    if kind == "n":
        await set_cfg("steps", int(arg))
        return await page("verify")
    if kind == "l":
        await set_cfg("post_limit", int(arg))
        return await page("story")
    if kind == "df":
        await set_cfg("fsub", [c for c in s["fsub"] if c != int(arg)])
        return await page("fsub")
    if kind == "dt":
        items = await stories()
        if int(arg) < len(items):
            await db.targets.delete_one({"_id": items[int(arg)]["_id"]})
        return await page("story")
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
        return await show(q, sc(hint), IM([[btn("❌ Cancel", "p:" + PAGE[arg])]]))
