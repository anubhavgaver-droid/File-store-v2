import time
from pyrogram import Client
from database import db


@Client.on_chat_join_request()
async def on_request(_, r):
    await db.requests.update_one({"_id": f"{r.chat.id}:{r.from_user.id}"},
                                 {"$set": {"at": time.time()}}, upsert=True)
