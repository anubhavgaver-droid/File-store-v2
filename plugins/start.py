from pyrogram import Client, filters, enums
from pyrogram.types import InlineKeyboardButton as IB, InlineKeyboardMarkup as IM
import time
from config import ADMINS
from database import db, cfg
from helpers.utils import sc, btn, log, send_page
from helpers.panel import home_kb
from helpers.delivery import deliver
from helpers.verify import redeem


@Client.on_message(filters.command("start") & filters.private)
async def start(_, m):
    uid = m.from_user.id
    new = await db.users.update_one({"_id": uid}, {"$setOnInsert": {"joined": time.time()}}, upsert=True)
    if new.upserted_id:
        await log(f"New user: {m.from_user.mention} <code>{uid}</code>")
    u = await db.users.find_one({"_id": uid})
    if u.get("banned"):
        return
    s = await cfg()
    arg = m.command[1] if len(m.command) > 1 else ""
    if arg.startswith("v_"):
        return await redeem(uid, arg[2:], u, s)
    if arg:
        return await deliver(uid, arg)
    text = sc("<b>Hello {n}!</b>\n\nI store files and share them with a permanent link.").format(
        n=m.from_user.mention)
    await send_page(uid, s["img_start"], text, home_kb(uid))
