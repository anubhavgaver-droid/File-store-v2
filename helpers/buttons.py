"""Messages with real one-tap COPY buttons. They go straight through the Telegram Bot API, so they work
whatever the Pyrogram fork supports. If that fails, the same message is sent with Share buttons only."""
from types import SimpleNamespace
from urllib.parse import quote

import aiohttp
from pyrogram.types import InlineKeyboardButton as IB, InlineKeyboardMarkup as IM

from client import app
from helpers.style import ib
from helpers.utils import sc


def share_url(link):
    return "https://t.me/share/url?url=" + quote(link, safe="")


def link_rows(links):
    """Button rows as plain specs: {'text', 'copy' | 'url'}."""
    if links["perm"]:
        return [[{"text": "📋 Copy Permanent", "copy": links["perm"]}, {"text": "📋 Copy Bot Link", "copy": links["direct"]}],
                [{"text": "🔁 Share Permanent", "url": share_url(links["perm"])},
                 {"text": "🔁 Share Bot Link", "url": share_url(links["direct"])}]]
    return [[{"text": "🔁 Share", "url": share_url(links["direct"])}]]


def link_text(links, head=""):
    if links["perm"]:
        body = f"🌐 <b>Permanent link</b>\n<code>{links['perm']}</code>\n\n🤖 <b>Bot link</b>\n<code>{links['direct']}</code>"
    else:
        body = f"<code>{links['direct']}</code>"
        if links["warn"]:
            body += "\n\n⚠️ Permanent link is ON, but no website link could be made. Set the Web URL in File settings."
    return (head + "\n\n" if head else "") + body


def _library_markup(rows):
    """Last resort: the same rows with the copy buttons left out (Share buttons only)."""
    kept = [[ib(sc(b["text"]), "primary", url=b["url"]) for b in row if "url" in b] for row in rows]
    return IM([r for r in kept if r])


def _raw_markup(rows):
    out = []
    for row in rows:
        r = []
        for b in row:
            j = {"text": sc(b["text"]), "style": "success" if "copy" in b else "primary"}
            if "copy" in b:
                j["copy_text"] = {"text": b["copy"][:256]}
            else:
                j["url"] = b["url"]
            r.append(j)
        out.append(r)
    return {"inline_keyboard": out}


async def bot_api(method, payload):
    token = getattr(app, "bot_token", None)
    if not token:
        raise RuntimeError("no bot token")
    async with aiohttp.ClientSession() as s:
        async with s.post(f"https://api.telegram.org/bot{token}/{method}", json=payload,
                          timeout=aiohttp.ClientTimeout(total=20)) as r:
            data = await r.json()
    if not data.get("ok"):
        raise RuntimeError(f"{method}: {data.get('description')}")
    return data["result"]


async def send_links(m, text, links, quote_reply=False):
    """Reply to message `m` with the link(s) and Copy / Share buttons."""
    rows, text = link_rows(links), sc(link_text(links, text))
    payload = {"chat_id": m.chat.id, "text": text, "parse_mode": "HTML", "reply_markup": _raw_markup(rows),
               "link_preview_options": {"is_disabled": True}}
    if quote_reply:
        payload["reply_parameters"] = {"message_id": m.id, "allow_sending_without_reply": True}
    try:
        res = await bot_api("sendMessage", payload)
        return SimpleNamespace(id=res["message_id"])
    except Exception as e:
        print("copy buttons:", e)
    try:
        return await m.reply(text, reply_markup=_library_markup(rows), quote=quote_reply)
    except TypeError:  # newer Kurigram has no quote argument
        return await m.reply(text, reply_markup=_library_markup(rows))
