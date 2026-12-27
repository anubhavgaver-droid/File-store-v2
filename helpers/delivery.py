import asyncio, time
from pyrogram.types import InlineKeyboardButton as IB, InlineKeyboardMarkup as IM
from client import app
from helpers.style import ib
from config import DB_CHANNEL, ADMINS
from database import db, cfg
from helpers.utils import sc, btn, safe, send_page
from helpers.links import decode
from helpers.force_sub import missing_channels, invite
from helpers.verify import ask_verify
from helpers.state import running

tasks = set()


async def delete_later(chat, ids, seconds):
    await asyncio.sleep(seconds)
    await app.delete_messages(chat, ids)

async def deliver(uid, payload):
    s = await cfg()
    u = await db.users.find_one({"_id": uid}) or {}
    premium = u.get("premium_until", 0) > time.time()
    if premium:
        s = {**s, "fsub": [], "verify": False, "auto_delete": 0, "sponsor": ""}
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
    if uid in running:
        return await app.send_message(uid, sc("A delivery is already running. Wait or cancel it."))
    running[uid] = asyncio.Event()
    # run in the background so the Cancel button is handled while files are sending
    task = asyncio.create_task(send_files(uid, doc["ids"], s, doc.get("chat", DB_CHANNEL)))
    tasks.add(task)
    task.add_done_callback(tasks.discard)


def sponsor_rows(s):
    return [[ib(s["sponsor_name"], "success", url=s["sponsor"])]] if s["sponsor"] else []


async def send_files(uid, ids, s, chat=DB_CHANNEL):
    stop, sent, wait = running[uid], [], None
    try:
        wait = await app.send_message(
            uid, sc("<b>Please wait...</b>\n\nSending {n} files.").format(n=len(ids)),
            reply_markup=IM(sponsor_rows(s) + [[btn("❌ Cancel", "stopdl")]]))
        for i in range(0, len(ids), 200):
            if stop.is_set():
                break
            for m in await safe(app.get_messages, chat, ids[i:i + 200]):
                if stop.is_set():
                    break
                if not m.empty:
                    c = await safe(m.copy, uid, protect_content=s["protect"])
                    sent.append(c.id)
        if stop.is_set():
            await wait.edit_text(sc("Delivery cancelled. {n} files sent.").format(n=len(sent)))
        else:
            await wait.delete()
        if s["auto_delete"] and sent:
            rows = sponsor_rows(s)
            note = await app.send_message(
                uid, sc("These files will be deleted in {m} minutes. Save them.").format(
                    m=s["auto_delete"]), reply_markup=IM(rows) if rows else None)
            task = asyncio.create_task(delete_later(uid, sent + [note.id], s["auto_delete"] * 60))
            tasks.add(task)
            task.add_done_callback(tasks.discard)
    except Exception as e:
        print("delivery:", uid, e)
        if wait:
            await wait.edit_text(sc("Delivery failed. Open the link again."))
    finally:
        running.pop(uid, None)
