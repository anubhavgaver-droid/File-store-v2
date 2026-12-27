from pyrogram.types import InlineKeyboardButton as IB, InlineKeyboardMarkup as IM
from client import app
from helpers.style import ib, random_style
from config import DB_CHANNEL
from database import db, cfg
from helpers.utils import sc, safe, send_page
from helpers.links import make_link
from helpers.state import auto


async def publish():
    s, job = await cfg(), dict(auto)
    auto.clear()
    if not job.get("ids"):
        return
    t = await db.targets.find_one({"_id": job["t"]["_id"]})
    link = await make_link(sorted(job["ids"]), notify=False)
    new = {"a": job["a"], "b": job["b"], "n": len(job["ids"]), "link": link}
    buttons = t.get("buttons", [])
    post = t.get("post")
    same = [i for i, x in enumerate(buttons) if (x["a"], x["b"]) == (new["a"], new["b"])]
    if same:
        buttons[same[0]] = new
    elif len(buttons) >= s["post_limit"]:
        buttons, post = [new], None
    else:
        buttons.append(new)
    text = f"<b>{t['name']}</b>\n\n" + sc("Episodes: {a}-{b}\nTotal files: {n}").format(
        a=min(x["a"] for x in buttons), b=max(x["b"] for x in buttons),
        n=sum(x["n"] for x in buttons))
    flat = [ib(f"{x['a']}-{x['b']}", random_style(), url=x["link"]) for x in buttons]
    kb = IM([flat[i:i + 2] for i in range(0, len(flat), 2)])
    try:
        if post:
            edit = app.edit_message_caption if t.get("photo") else app.edit_message_text
            try:
                await safe(edit, t["chat"], post, text, reply_markup=kb)
            except Exception as e:
                print("edit:", e)
                post = None
        if not post:
            post = (await send_page(t["chat"], t.get("photo"), text, kb, t.get("topic"))).id
        await db.targets.update_one({"_id": t["_id"]}, {"$set": {"buttons": buttons, "post": post}})
        await app.send_message(DB_CHANNEL, sc("Posted successfully."))
    except Exception as e:
        await app.send_message(DB_CHANNEL, sc("Post failed: ") + type(e).__name__ + f"\n{link}")
