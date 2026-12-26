from pyrogram import Client, filters, enums
from pyrogram.types import InlineKeyboardButton as IB, InlineKeyboardMarkup as IM
import time
from config import ADMINS
from database import db, cfg
from helpers.utils import sc, btn, log, send_page
from helpers.panel import home_kb, home_text
from helpers.delivery import deliver
from helpers.verify import redeem


@Client.on_message(filters.command("start") & filters.private)
async def start(_, m):
    uid = m.from_user.id
    new = await db.users.update_one({"_id": uid}, {"$setOnInsert": {"joined": time.time()}}, upsert=True)
    if new.upserted_id:
        user = m.from_user
        username = f"@{user.username}" if user.username else "none"
        await log(f"#NewUser\n\nName: {user.mention}\nID: <code>{uid}</code>\nUsername: {username}")
    u = await db.users.find_one({"_id": uid})
    if u.get("banned"):
        return
    s = await cfg()
    arg = m.command[1] if len(m.command) > 1 else ""
    if arg.startswith("v_"):
        return await redeem(uid, arg[2:], u, s)
    if arg:
        return await deliver(uid, arg)
    text = home_text(m.from_user)
    await send_page(uid, s["img_start"], text, home_kb(uid))
