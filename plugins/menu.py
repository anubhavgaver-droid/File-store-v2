from html import escape

from pyrogram import Client
from pyrogram.types import InlineKeyboardMarkup as IM

from config import ADMINS
from database import DEFAULTS, cfg, set_cfg
from helpers.utils import sc, btn, show, VERSION
from helpers.panel import render, stories, home_kb, home_text, PAGE
from helpers.publisher import publish
from helpers.state import state, auto, running
from helpers.verify import shorten, clean_domain
from database import db


ABOUT = sc("<b>About</b>\n\nVersion: {v}\nLibrary: Pyrofork\nLanguage: Python 3.11\nDatabase: MongoDB")

FEATURES = sc("<b>Features</b>\n\n• Single, batch and custom batch links\n• Auto story posting\n"
              "• Force subscribe with join request\n• 1 to 3 step verification\n"
              "• Auto delete and content protection\n• Broadcast, stats, ban, logs")

HELP = sc("<b>Help</b>\n\nOpen a file link, join the channels and verify if asked.")

ACCESS = [("5 min", 5), ("10 min", 10), ("30 min", 30), ("1 hour", 60), ("1 day", 1440)]
PRESETS = dict(
    t1=ACCESS, t2=ACCESS, t3=ACCESS,
    auto_delete=[("🚫 Off", 0), ("5 min", 5), ("10 min", 10), ("30 min", 30)],
    min_wait=[("🚫 Off", 0), ("30 sec", 30), ("40 sec", 40), ("60 sec", 60)])
LABELS = dict(t1="Step 1 access time", t2="Step 2 access time", t3="Step 3 access time",
              auto_delete="Auto delete", min_wait="Anti bypass")
REMOVABLE = ("short_domain", "short_api", "tutorial", "log_channel", "sponsor", "web_url", "perm_format", "perm_bot",
             "img_start", "img_verify", "img_fsub", "img_about")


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
    if d == "stopdl":
        if uid in running:
            running[uid].set()
            return await q.answer(sc("Stopping..."))
        return await q.answer(sc("Nothing is being sent."))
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
    if kind == "v":
        key, value = arg.split(":")
        state.pop(uid, None)
        await set_cfg(key, int(value))
        return await page(PAGE[key])
    if kind == "o" and arg in REMOVABLE:
        state.pop(uid, None)
        await set_cfg(arg, DEFAULTS[arg])
        if arg in ("short_domain", "short_api"):
            await set_cfg("verify", False)  # verification cannot work without them
        return await page(PAGE[arg])
    if kind == "e" and arg in PRESETS:
        state.pop(uid, None)
        buttons = [btn(("✅ " if s[arg] == v else "") + label, f"v:{arg}:{v}") for label, v in PRESETS[arg]]
        rows = [buttons[i:i + 2] for i in range(0, len(buttons), 2)]
        rows.append([btn("✏️ Custom", f"c:{arg}")])
        rows.append([btn("🔙 Back", "p:" + PAGE[arg])])
        unit = "seconds" if arg == "min_wait" else "minutes"
        return await show(q, sc(f"<b>{LABELS[arg]}</b>\n\nNow: {s[arg]} {unit}"), IM(rows))
    if kind in ("e", "c"):
        state[uid] = {"mode": "set", "key": arg}
        if arg.startswith("img_"):
            hint = "Send a photo."
        elif arg in ("fsub_add", "log_channel"):
            hint = "Send the channel id or forward a post from it."
        elif arg == "sponsor":
            hint = "Send the channel link, or Button name | link."
        elif arg == "t_add":
            hint = "Send the story name."
        elif arg == "perm_format":
            hint = ("Send the permanent link format. A plain address like https://my.page gives https://my.page/f/CODE. "
                    "Or use placeholders: {payload} {bot} {web}, e.g. https://my.vercel.app/?p={payload}")
        elif arg == "perm_bot":
            hint = "Send the bot username (without @). Permanent links will open THIS bot. Off = the bot that is running."
        elif arg == "bc":
            hint = "Send the message to broadcast."
        elif kind == "c":
            hint = "Send the number of seconds." if arg == "min_wait" else "Send the number of minutes."
        else:
            hint = "Send the new value."
        rows = [[btn("🚫 Off / Remove", f"o:{arg}")]] if arg in REMOVABLE else []
        rows.append([btn("❌ Cancel", "p:" + PAGE[arg])])
        return await show(q, sc(hint), IM(rows))
