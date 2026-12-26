import asyncio, re
from pyrogram.errors import FloodWait
from pyrogram.types import InlineKeyboardButton as IB, InlineKeyboardMarkup as IM
from client import app
from database import cfg


SC = str.maketrans("abcdefghijklmnopqrstuvwxyz", "ᴀʙᴄᴅᴇꜰɢʜɪᴊᴋʟᴍɴᴏᴘǫʀꜱᴛᴜᴠᴡxʏᴢ")

def sc(text):
    parts = re.split(r"(<[^>]+>|\{[^}]*\}|https?://\S+|/\w+)", text)
    return "".join(p if i % 2 else p.translate(SC) for i, p in enumerate(parts))

def btn(text, data=None, url=None):
    return IB(sc(text), url=url) if url else IB(sc(text), callback_data=data)

async def safe(fn, *a, **k):
    while True:
        try:
            return await fn(*a, **k)
        except FloodWait as e:
            await asyncio.sleep(e.value + 1)

async def log(text):
    ch = (await cfg())["log_channel"]
    if ch:
        try:
            await safe(app.send_message, ch, text)
        except Exception as e:
            print("log:", e)

async def send_page(chat, image, text, kb=None):
    if image:
        try:
            return await app.send_photo(chat, image, caption=text, reply_markup=kb)
        except Exception as e:
            print("image:", e)
    return await app.send_message(chat, text, reply_markup=kb)
