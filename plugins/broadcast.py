import asyncio

from pyrogram import Client, filters

from config import ADMINS
from database import db
from helpers.utils import sc, safe


@Client.on_message(filters.command("broadcast") & filters.private & filters.user(ADMINS))
async def broadcast(_, m):
    if not m.reply_to_message:
        return await m.reply(sc("Reply to a message with /broadcast"))
    ok = fail = 0
    async for u in db.users.find({"banned": {"$ne": True}}):
        try:
            await safe(m.reply_to_message.copy, u["_id"])
            ok += 1
        except Exception:
            fail += 1
        await asyncio.sleep(0.05)
    await m.reply(sc("Sent: {a}\nFailed: {b}").format(a=ok, b=fail))
