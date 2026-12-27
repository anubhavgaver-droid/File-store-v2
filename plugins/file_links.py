import asyncio, re
from pyrogram import Client, filters
from pyrogram.types import ReplyKeyboardMarkup, ReplyKeyboardRemove, KeyboardButton
from config import ADMINS, DB_CHANNEL
from database import cfg
from helpers.utils import sc, safe
from helpers.buttons import send_links
from helpers.links import make_links, store, admin_chat_id, existing
from helpers.state import state
from helpers.compat import forwarded
from helpers.style import color
from plugins.premium import safe_input

admin = filters.private & filters.user(ADMINS)


KB = ReplyKeyboardMarkup([[KeyboardButton("✅ Done", **color("success")),
                           KeyboardButton("❌ Cancel", **color("danger"))]], resize_keyboard=True)

@Client.on_message(filters.command(["genlink", "batch", "custom", "cancel"]) & admin)
async def modes(_, m):
    cmd, uid = m.command[0], m.from_user.id
    if cmd == "cancel":
        state.pop(uid, None)
        return await m.reply(sc("Cancelled."), reply_markup=ReplyKeyboardRemove())
    state[uid] = {"mode": cmd, "ids": []}
    text = {"genlink": "Send any file or message.",
            "batch": "Forward the first message or send its link.",
            "custom": "Send items one by one, then press Done."}[cmd]
    await m.reply(sc(text), reply_markup=KB if cmd == "custom" else None)

def source(m):
    if src := forwarded(m):
        return src
    x = re.search(r"t\.me/(c/)?([\w]+)/(?:\d+/)?(\d+)", m.text or "")
    if x:
        chat = int("-100" + x[2]) if x[1] else x[2]
        return chat, int(x[3])

@Client.on_message(admin & ~filters.regex(r"^/"), group=1)
async def inbox(_, m):
    uid = m.from_user.id
    st = state.get(uid)
    mode = st["mode"] if st else None
    if mode == "set":
        return
    if mode == "pm":  # premium settings input, never turn it into a link
        return await safe_input(m)
    if mode == "batch":
        src = source(m)
        if not src:
            return await m.reply(sc("Forward from a channel or send a message link."))
        if "first" not in st:
            st["first"] = src
            return await m.reply(sc("Now send the last message."))
        (chat, a), (chat2, b) = st["first"], src
        if chat != chat2 or abs(b - a) >= 1000:
            return await m.reply(sc("Same channel only, 1000 messages maximum."))
        state.pop(uid)
        try:
            chat = await admin_chat_id(chat)
            ids = await existing(chat, list(range(min(a, b), max(a, b) + 1)))
        except Exception as e:
            return await m.reply(sc("Failed. Make me admin there.") + f" ({type(e).__name__})")
        if not ids:
            return await m.reply(sc("No messages found."))
        return await send_links(m, sc("✅ Batch link ready ({n} files).").format(n=len(ids)), await make_links(ids, chat=chat))
    if mode == "custom":
        if m.text == "❌ Cancel":
            state.pop(uid)
            return await m.reply(sc("Cancelled."), reply_markup=ReplyKeyboardRemove())
        if m.text == "✅ Done":
            await asyncio.sleep(2)
            state.pop(uid)
            ids = await store(m.chat.id, sorted(st["ids"]))
            if not ids:
                return await m.reply(sc("Nothing added."), reply_markup=ReplyKeyboardRemove())
            await m.reply(sc("Done."), reply_markup=ReplyKeyboardRemove())  # the reply keyboard goes away first
            return await send_links(m, sc("✅ Custom link ready ({n} files).").format(n=len(ids)), await make_links(ids))
        st["ids"].append(m.id)
        return
    if mode == "genlink" or (await cfg())["auto_link"]:
        state.pop(uid, None)
        if (src := forwarded(m)) and src[1]:
            try:  # serve straight from the source channel when possible
                chat = await admin_chat_id(src[0])
                return await send_links(m, sc("✅ Link ready."), await make_links([src[1]], chat=chat), quote_reply=True)
            except Exception as e:
                print("source:", e)
        c = await safe(m.copy, DB_CHANNEL)
        await send_links(m, sc("✅ Link ready."), await make_links([c.id]), quote_reply=True)
