from pyrogram.types import InlineKeyboardButton as IB, InlineKeyboardMarkup as IM
from config import ADMINS
from database import db
from helpers.utils import sc, btn


LABELS = dict(verify="Verification", steps="Steps per day", t1="Step 1 access (min)",
              t2="Step 2 access (min)", t3="Step 3 access (min)", short_domain="Shortener domain",
              short_api="Shortener API", tutorial="Tutorial link", min_wait="Anti bypass (sec)",
              auto_delete="Auto delete (min)", protect="Protect content", auto_link="Auto link",
              post_limit="Buttons per post", fsub="Force sub channels", log_channel="Log channel",
              img_start="Start image", img_verify="Verify image", img_fsub="Join image",
              img_about="About image")

def panel_kb(s):
    rows = []
    keys = list(LABELS)
    for i in range(0, len(keys), 2):
        row = []
        for k in keys[i:i + 2]:
            v = s[k]
            tail = (": on" if v else ": off") if isinstance(v, bool) else (
                f": {v}" if k in ("steps", "post_limit", "t1", "t2", "t3", "auto_delete", "min_wait") else "")
            row.append(btn(LABELS[k] + tail, f"set:{k}"))
        rows.append(row)
    rows.append([btn("📊 Stats", "stats"), btn("📜 Commands", "cmds"), btn("🔙 Back", "home")])
    return IM(rows)

async def stats_text():
    return sc("Users: {u}\nLinks: {l}\nStories: {t}").format(
        u=await db.users.count_documents({}), l=await db.links.count_documents({}),
        t=await db.targets.count_documents({}))

ADMIN_HELP = sc("<b>Commands</b>\n\n/genlink - single link\n/batch - first and last message\n"
                "/custom - add one by one\n/target Name | -100id - story channel (reply to a poster)\n"
                "/targets - list\n/deltarget Name\n/broadcast - reply to a message\n"
                "/ban id, /unban id\n/stats\n/cancel")

def home_kb(uid):
    rows = [[btn("ℹ️ About", "about"), btn("❓ Help", "help")]]
    if uid in ADMINS:
        rows.append([btn("⚙️ Admin panel", "panel")])
    return IM(rows)
