from pyrogram import Client, filters, enums
import re
from config import ADMINS
from database import db, DEFAULTS, cfg, set_cfg
from helpers.utils import sc
from helpers.panel import panel_kb, stats_text
from helpers.state import state

admin = filters.private & filters.user(ADMINS)


@Client.on_message(filters.command(["target", "targets", "deltarget", "stats", "ban", "unban"]) & admin)
async def manage(_, m):
    cmd = m.command[0]
    arg = m.text.split(maxsplit=1)[1].strip() if len(m.command) > 1 else ""
    if cmd == "stats":
        return await m.reply(await stats_text())
    if cmd == "targets":
        rows = [f"• {t['name']} → <code>{t['chat']}</code>" async for t in db.targets.find()]
        return await m.reply("\n".join(rows) or sc("No targets."))
    if cmd == "deltarget":
        r = await db.targets.delete_one({"_id": arg.casefold()})
        return await m.reply(sc("Removed." if r.deleted_count else "Not found."))
    if cmd == "target":
        x = re.match(r"(.+?)\s*\|\s*(-100\d+)$", arg)
        if not x:
            return await m.reply(sc("Use: /target Story Name | -100xxxx"))
        data = {"name": x[1], "chat": int(x[2])}
        if m.reply_to_message and m.reply_to_message.photo:
            data["photo"] = m.reply_to_message.photo.file_id
        await db.targets.update_one({"_id": x[1].casefold()}, {"$set": data}, upsert=True)
        return await m.reply(sc("Target saved."))
    if cmd in ("ban", "unban"):
        if not arg.isdigit():
            return await m.reply(sc("Send a user id."))
        await db.users.update_one({"_id": int(arg)}, {"$set": {"banned": cmd == "ban"}}, upsert=True)
        return await m.reply(sc("Updated."))


@Client.on_message(admin & ~filters.regex(r"^/"), group=2)
async def setting_input(_, m):
    uid = m.from_user.id
    st = state.get(uid)
    if not st or st["mode"] != "set":
        return
    key, text = st["key"], (m.text or "").strip()
    try:
        if text.lower() == "off":
            val = DEFAULTS[key]
        elif key.startswith("img_"):
            val = m.photo.file_id
        elif key == "fsub":
            val = [int(x) for x in text.split()]
        elif isinstance(DEFAULTS[key], int):
            val = int(text)
            if val < 0:
                raise ValueError
        else:
            val = text.removeprefix("https://").strip("/") if key == "short_domain" else text
    except (ValueError, AttributeError):
        return await m.reply(sc("Invalid value, send again or /cancel"))
    await set_cfg(key, val)
    state.pop(uid)
    return await m.reply(sc("Saved."), reply_markup=panel_kb(await cfg()))
