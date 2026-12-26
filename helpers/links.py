import base64, secrets, time
from client import app
from config import DB_CHANNEL
from database import db
from helpers.utils import sc, safe, log


def encode(key):
    return base64.urlsafe_b64encode(key.encode()).decode().rstrip("=")

def decode(s):
    return base64.urlsafe_b64decode(s + "=" * (-len(s) % 4)).decode()

async def make_link(ids, notify=True):
    key = secrets.token_hex(6)
    await db.links.insert_one({"_id": key, "ids": ids, "at": time.time()})
    link = f"https://t.me/{app.me.username}?start={encode(key)}"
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
