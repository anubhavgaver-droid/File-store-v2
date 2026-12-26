import asyncio, re
from pyrogram import Client, filters
from pyrogram.types import InlineKeyboardButton as IB, InlineKeyboardMarkup as IM
from config import DB_CHANNEL
from database import db
from helpers.utils import sc, btn
from helpers.publisher import publish
from helpers.state import auto


HEAD = re.compile(r"^(.+?)\s+(\d+)\s*(?:-|–|—|−|to|minus)\s*(\d+)$", re.I)

@Client.on_message(filters.chat(DB_CHANNEL) & filters.incoming)
async def db_channel(_, m):
    text = (m.text or "").strip()
    head = HEAD.match(text)
    if head:
        t = await db.targets.find_one({"_id": head[1].casefold()})
        if t:
            auto.clear()
            auto.update(t=t, a=int(head[2]), b=int(head[3]), ids=[])
            await m.reply(sc("Started. Send files, then write done."))
        else:
            await m.reply(sc("Story not found. Add it with /target"))
    elif text.casefold() == "done" and auto.get("ids") is not None:
        await asyncio.sleep(3)
        need, got = auto["b"] - auto["a"] + 1, len(auto["ids"])
        if need != got:
            auto["confirm"] = True
            return await m.reply(sc("Expected {a} files, got {b}. Post anyway?").format(a=need, b=got),
                                 reply_markup=IM([[btn("Yes", "auto:yes"), btn("No", "auto:no")]]))
        await publish()
    elif text.casefold() == "cancel":
        auto.clear()
    elif "ids" in auto and not m.service:
        auto["ids"].append(m.id)
