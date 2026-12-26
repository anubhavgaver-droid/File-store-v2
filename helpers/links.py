import base64, os, secrets, time
from client import app
from config import DB_CHANNEL
from database import db, cfg
from helpers.utils import sc, safe, log


def encode(key):
    return base64.urlsafe_b64encode(key.encode()).decode().rstrip("=")

def decode(s):
    return base64.urlsafe_b64decode(s + "=" * (-len(s) % 4)).decode()

def web_base(s):
    web = (s["web_url"] or os.getenv("RENDER_EXTERNAL_URL", "")).strip().rstrip("/")
    return web if not web or "://" in web else "https://" + web


def permanent_url(s, payload):
    """The permanent (website) link, or None when it is OFF or cannot be made.

    'Link format' (File settings) decides the address:
      empty                      -> <Web URL or Render address>/f/<payload>      (this server, the default)
      https://my.page            -> https://my.page/f/<payload>                  (your domain forwards /f/* here)
      text with placeholders     -> {payload} the link data, {bot} bot username, {web} the server address
                                    e.g. https://my.vercel.app/?p={payload}  (a static page, no server needed)
    """
    if not s["permanent"]:
        return None
    fmt, web = (s["perm_format"] or "").strip(), web_base(s)
    if fmt and not fmt.startswith(("http://", "https://")):
        fmt = ""  # not a web address: ignored
    if fmt and not any(p in fmt for p in ("{payload}", "{bot}", "{web}")):
        fmt = fmt.rstrip("/") + "/f/{payload}"
    if not fmt:
        fmt = "{web}/f/{payload}"
    if "{web}" in fmt and not web:
        return None
    bot = (s["perm_bot"] or "").lstrip("@") or app.me.username
    return fmt.replace("{payload}", payload).replace("{bot}", bot).replace("{web}", web)


async def make_links(ids, notify=True, chat=DB_CHANNEL):
    """Both links of one stored set: the normal bot link and, when Permanent link is ON, the website link."""
    key = secrets.token_hex(6)
    await db.links.insert_one({"_id": key, "chat": chat, "ids": ids, "at": time.time()})
    payload, s = encode(key), await cfg()
    links = {"direct": f"https://t.me/{app.me.username}?start={payload}", "perm": permanent_url(s, payload)}
    links["warn"] = bool(s["permanent"]) and not links["perm"]  # ON, but no website link could be made
    if notify:
        await log(f"{sc('New link')} ({len(ids)}): {links['perm'] or links['direct']}")
    return links


async def make_link(ids, notify=True, chat=DB_CHANNEL):
    """One link only (channel posts use it): the permanent link when ON, otherwise the bot link."""
    links = await make_links(ids, notify, chat)
    return links["perm"] or links["direct"]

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
