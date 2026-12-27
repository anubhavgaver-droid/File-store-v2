import inspect
import asyncio, re
from pyrogram.errors import FloodWait
from pyrogram.types import InlineKeyboardButton as IB, InlineKeyboardMarkup as IM, InputMediaPhoto
from client import app
from helpers.style import ib, pick
from database import cfg


VERSION = "2.5"

SC = str.maketrans("abcdefghijklmnopqrstuvwxyz", "ᴀʙᴄᴅᴇꜰɢʜɪᴊᴋʟᴍɴᴏᴘǫʀꜱᴛᴜᴠᴡxʏᴢ")

def sc(text):
    parts = re.split(r"(<[^>]+>|\{[^}]*\}|https?://\S+|/\w+)", text)
    return "".join(p if i % 2 else p.translate(SC) for i, p in enumerate(parts))

def btn(text, data=None, url=None):
    style = pick(text)  # chosen before the small caps change the letters
    return ib(sc(text), style, url=url) if url else ib(sc(text), style, callback_data=data)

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

async def send_page(chat, image, text, kb=None, topic=None):
    extra = {}
    if topic:  # post inside that forum topic
        send = app.send_photo if image else app.send_message
        name = "message_thread_id" if "message_thread_id" in inspect.signature(send).parameters \
            else "reply_to_message_id"
        extra = {name: topic}
    if image:
        try:
            return await app.send_photo(chat, image, caption=text, reply_markup=kb, **extra)
        except Exception as e:
            print("image:", e)
    return await app.send_message(chat, text, reply_markup=kb, **extra)


async def show(q, text, kb, image=None, drop_photo=False):
    """Edit the pressed message in place, whether it is a photo or plain text."""
    msg = q.message
    try:
        if msg.photo:
            if image:
                return await msg.edit_media(InputMediaPhoto(image, caption=text), reply_markup=kb)
            if not drop_photo:
                return await msg.edit_caption(text, reply_markup=kb)
        elif not image:
            return await msg.edit_text(text, reply_markup=kb)
        # Telegram cannot turn a photo into text (or back), so replace the message
        await msg.delete()
        await send_page(msg.chat.id, image, text, kb)
    except Exception as e:
        if "MESSAGE_NOT_MODIFIED" not in str(e):
            print("show:", e)
            await send_page(msg.chat.id, image, text, kb)
