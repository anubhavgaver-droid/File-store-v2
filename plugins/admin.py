from pyrogram import Client, filters, enums
import asyncio, re
from client import app
from config import ADMINS
from database import db, DEFAULTS, cfg, set_cfg
from helpers.utils import sc, safe
from helpers.panel import stats_text, render, PAGE
from helpers.state import state
from helpers.verify import clean_domain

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


def channel_id(m):
    if m.forward_from_chat:
        return m.forward_from_chat.id
    return int((m.text or "").strip())


@Client.on_message(admin & ~filters.regex(r"^/"), group=2)
async def setting_input(_, m):
    uid = m.from_user.id
    st = state.get(uid)
    if not st or st["mode"] != "set":
        return
    key, text = st["key"], (m.text or "").strip()
    off = text.lower() == "off"
    try:
        if key == "bc":
            state.pop(uid)
            ok = fail = 0
            async for u in db.users.find({"banned": {"$ne": True}}):
                try:
                    await safe(m.copy, u["_id"])
                    ok += 1
                except Exception:
                    fail += 1
                await asyncio.sleep(0.05)
            await m.reply(sc("Sent: {a}\nFailed: {b}").format(a=ok, b=fail))
        elif key == "t_add":
            if "name" not in st:
                if not text:
                    raise ValueError
                st["name"] = text
                return await m.reply(sc("Now send the channel id or forward a post from it."))
            if "chat" not in st:
                chat = channel_id(m)
                await app.get_chat(chat)
                st["chat"] = chat
                return await m.reply(sc("Send the poster photo, or send skip."))
            data = {"name": st["name"], "chat": st["chat"]}
            if m.photo:
                data["photo"] = m.photo.file_id
            elif text.lower() != "skip":
                raise ValueError
            await db.targets.update_one({"_id": st["name"].casefold()}, {"$set": data}, upsert=True)
        elif key == "fsub_add":
            chat = channel_id(m)
            await app.create_chat_invite_link(chat)  # fails if the bot is not admin
            old = (await cfg())["fsub"]
            if chat not in old:
                await set_cfg("fsub", old + [chat])
        elif key == "sponsor":
            name, link = "📢 Sponsor", "" if off else text
            if "|" in link:
                name, link = (x.strip() for x in link.split("|", 1))
            if link.startswith("@"):
                link = "https://t.me/" + link[1:]
            elif link.startswith("t.me/"):
                link = "https://" + link
            if not off and not link.startswith(("https://t.me/", "http://t.me/")):
                raise ValueError
            await set_cfg("sponsor", link)
            await set_cfg("sponsor_name", name)
        else:
            if off:
                val = DEFAULTS[key]
            elif key.startswith("img_"):
                val = m.photo.file_id
            elif key == "log_channel":
                val = channel_id(m)
            elif key == "perm_format":
                if not text.startswith(("http://", "https://")):
                    raise ValueError
                val = text
            elif key == "perm_bot":
                val = text.lstrip("@")
                if not re.fullmatch(r"[A-Za-z][A-Za-z0-9_]{4,31}", val):
                    raise ValueError
            elif isinstance(DEFAULTS[key], int):
                val = int(text)
                if val < 0:
                    raise ValueError
            elif not text:
                raise ValueError
            else:
                val = clean_domain(text) if key == "short_domain" else text
            await set_cfg(key, val)
    except Exception as e:
        return await m.reply(sc("Not saved, send again or /cancel") + f" ({type(e).__name__})")
    state.pop(uid, None)
    page, kb = await render(PAGE[key])
    await m.reply(page, reply_markup=kb)
