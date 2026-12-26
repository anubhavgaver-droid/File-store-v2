import re, secrets, time
from datetime import datetime, timedelta, timezone
from urllib.parse import quote
import aiohttp
from pyrogram.types import InlineKeyboardButton as IB, InlineKeyboardMarkup as IM
from client import app
from database import db
from helpers.utils import sc, btn, log, send_page


IST = timezone(timedelta(hours=5, minutes=30))

def clean_domain(text):
    """Keep only the host: handles Https://, http://, paths, spaces and hidden characters."""
    text = re.sub(r"[\s\u200b-\u200f\ufeff]", "", text or "").lower()
    text = re.sub(r"^[a-z]+:/*", "", text)
    return re.split(r"[/?#]", text)[0].strip(".")


async def shorten(url, s):
    api = f"https://{clean_domain(s['short_domain'])}/api?api={s['short_api'].strip()}&url={quote(url, safe='')}"
    async with aiohttp.ClientSession() as h:
        async with h.get(api, timeout=aiohttp.ClientTimeout(total=20)) as r:
            data = await r.json(content_type=None)
    return data["shortenedUrl"]

def done_steps(u, s):
    today = datetime.now(IST).date().isoformat()
    step = u.get("step", 0) if u.get("day") == today else 0  # midnight reset
    return 0 if step >= s["steps"] else step

async def ask_verify(uid, payload, u, s):
    token = secrets.token_urlsafe(9)
    await db.users.update_one({"_id": uid}, {"$set": {
        "token": token, "token_at": time.time(), "pending": payload}})
    try:
        url = await shorten(f"https://t.me/{app.me.username}?start=v_{token}", s)
    except Exception as e:
        await log(f"Shortener error: {type(e).__name__}")
        return await app.send_message(uid, sc("Verification is unavailable. Try again later."))
    step = done_steps(u, s) + 1
    rows = [[btn("✅ Verify now", url=url)]]
    if s["tutorial"]:
        rows.append([btn("📖 How to verify", url=s["tutorial"])])
    text = sc("<b>Verification {a}/{b}</b>\n\nComplete it to get {m} minutes of access.").format(
        a=step, b=s["steps"], m=s[f"t{step}"])
    await send_page(uid, s["img_verify"], text, IM(rows))

async def redeem(uid, token, u, s):
    if u.get("token") != token:
        return await app.send_message(uid, sc("This verification link is invalid or used."))
    await db.users.update_one({"_id": uid}, {"$unset": {"token": ""}})
    if time.time() - u["token_at"] < s["min_wait"]:
        return await app.send_message(uid, sc("Bypass detected. Open your file link again."))
    step = done_steps(u, s) + 1
    mins = s[f"t{step}"]
    await db.users.update_one({"_id": uid}, {"$set": {
        "step": step, "day": datetime.now(IST).date().isoformat(),
        "until": time.time() + mins * 60}})
    await log(f"Verified {uid}: {step}/{s['steps']}")
    kb = None
    if u.get("pending"):
        kb = IM([[btn("📂 Get files", url=f"https://t.me/{app.me.username}?start={u['pending']}")]])
    await app.send_message(uid, sc("Verified {a}/{b}. Access for {m} minutes.").format(
        a=step, b=s["steps"], m=mins), reply_markup=kb)
