import base64, os, secrets, time
from client import app
from config import DB_CHANNEL
from database import db, cfg
from helpers.utils import sc, safe, log


def encode(key):
    return base64.urlsafe_b64encode(key.encode()).decode().rstrip("=")

def decode(s):
    return base64.urlsafe_b64decode(s + "=" * (-len(s) % 4)).decode()

async def make_link(ids, notify=True, chat=DB_CHANNEL):
    key = secrets.token_hex(6)
    await db.links.insert_one({"_id": key, "chat": chat, "ids": ids, "at": time.time()})
    link = f"https://t.me/{app.me.username}?start={encode(key)}"
    s = await cfg()
    web = (s["web_url"] or os.getenv("RENDER_EXTERNAL_URL", "")).strip().rstrip("/")
    if s["permanent"] and web:
        if "://" not in web:
            web = "https://" + web
        link = f"{web}/f/{encode(key)}"
    if notify:
        await log(f"{sc('New link')} ({len(ids)}): {link}")
    return link

async def store(chat, msg_ids):
    """Copy messages into the DB channel and return the new ids."""
    out = []
    for i in range(0, len(msg_ids), 200):
        for m in await safe(app.get_messages, chat, msg_ids[i:i + 200]):
            if m.empty or m.service:
                continue
            c = await safe(m.copy, DB_CHANNEL)
            out.append(c.id)
    return out


async def admin_chat_id(chat):
    """Numeric id of a channel, only if the bot is admin there."""
    chat_id = (await app.get_chat(chat)).id
    me = await app.get_chat_member(chat_id, "me")
    if not me.privileges:
        raise PermissionError
    return chat_id


async def existing(chat, msg_ids):
    """Ids that still hold a real message."""
    out = []
    for i in range(0, len(msg_ids), 200):
        for m in await safe(app.get_messages, chat, msg_ids[i:i + 200]):
            if not (m.empty or m.service):
                out.append(m.id)
    return out
