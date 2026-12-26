import asyncio, time
from pyrogram.types import InlineKeyboardButton as IB, InlineKeyboardMarkup as IM
from client import app
from config import DB_CHANNEL, ADMINS
from database import db, cfg
from helpers.utils import sc, btn, safe, send_page
from helpers.links import decode
from helpers.force_sub import missing_channels, invite
from helpers.verify import ask_verify


async def delete_later(chat, ids, seconds):
    await asyncio.sleep(seconds)
    await app.delete_messages(chat, ids)

async def deliver(uid, payload):
    s = await cfg()
    u = await db.users.find_one({"_id": uid}) or {}
    missing = await missing_channels(uid, s)
    if missing:
        rows = [[btn(f"📢 Join channel {i}", url=await invite(c))] for i, c in enumerate(missing, 1)]
        rows.append([btn("🔄 Try again", url=f"https://t.me/{app.me.username}?start={payload}")])
        return await send_page(uid, s["img_fsub"], sc("<b>Join or send a request, then try again.</b>"), IM(rows))
    if s["verify"] and uid not in ADMINS and u.get("until", 0) < time.time():
        return await ask_verify(uid, payload, u, s)
    try:
        doc = await db.links.find_one({"_id": decode(payload)})
    except Exception:
        doc = None
    if not doc:
        return await app.send_message(uid, sc("Invalid or removed link."))
    sent = []
    found = []
    for i in range(0, len(doc["ids"]), 200):
        found += await safe(app.get_messages, DB_CHANNEL, doc["ids"][i:i + 200])
    for m in found:
        if not m.empty:
            c = await safe(m.copy, uid, protect_content=s["protect"])
            sent.append(c.id)
    if s["auto_delete"] and sent:
        note = await app.send_message(uid, sc("These files will be deleted in {m} minutes. Save them.").format(
            m=s["auto_delete"]))
        asyncio.create_task(delete_later(uid, sent + [note.id], s["auto_delete"] * 60))
