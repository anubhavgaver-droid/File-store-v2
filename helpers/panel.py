from pyrogram.types import InlineKeyboardButton as IB, InlineKeyboardMarkup as IM

from client import app
from config import ADMINS
from database import db, cfg
from helpers.utils import sc, btn

# which panel page each typed setting returns to
PAGE = dict(short_domain="verify", short_api="verify", tutorial="verify", min_wait="verify",
            t1="verify", t2="verify", t3="verify", img_verify="verify", img_fsub="fsub",
            fsub_add="fsub", t_add="story", auto_delete="files", sponsor="files", web_url="files", redirect_timer="files", perm_bot="files", log_channel="other",
            img_start="other", img_about="other", bc="main")


def home_kb(uid):
    rows = [[btn("ℹ️ About", "about"), btn("❓ Help", "help")]]
    rows.append([btn("💎 Premium", "pm:shop")])
    if uid in ADMINS:
        rows.append([btn("⚙️ Admin panel", "p:main")])
    return IM(rows)


def home_text(user):
    return sc("<b>Hello {n}!</b>\n\nI store files and share them with a permanent link.").format(
        n=user.mention)


def onoff(v):
    return "✅ on" if v else "❌ off"


def mark(v):
    return "✅ set" if v else "➕ add"


async def stats_text():
    return sc("Users: {u}\nLinks: {l}\nStories: {t}").format(
        u=await db.users.count_documents({}), l=await db.links.count_documents({}),
        t=await db.targets.count_documents({}))


async def stories():
    return [t async for t in db.targets.find().sort("_id", 1)]


async def render(page):
    s = await cfg()
    title, rows = "Admin panel", []
    if page == "main":
        rows = [[btn("🔐 Verification", "p:verify"), btn("📢 Force subscribe", "p:fsub")],
                [btn("📚 Story channels", "p:story"), btn("📁 File settings", "p:files")],
                [btn("📣 Broadcast", "e:bc"), btn("📊 Stats", "p:stats")],
                [btn("💎 Premium", "pm:admin"), btn("🛠 Other settings", "p:other")],
                [btn("🔙 Back", "home")]]
    elif page == "verify":
        title = f"Verification\n\nStatus: {onoff(s['verify'])}\nSteps per day: {s['steps']}"
        rows = [[btn(f"Verification {onoff(s['verify'])}", "g:verify:verify")],
                [btn(("✅ " if s["steps"] == n else "") + f"1/{n}", f"n:{n}") for n in (1, 2, 3)],
                [btn(f"Time {i}: {s[f't{i}']}m", f"e:t{i}") for i in range(1, s["steps"] + 1)],
                [btn(f"Domain {mark(s['short_domain'])}", "e:short_domain"),
                 btn(f"API {mark(s['short_api'])}", "e:short_api")],
                [btn(f"Tutorial {mark(s['tutorial'])}", "e:tutorial"),
                 btn(f"Anti bypass: {s['min_wait']}s", "e:min_wait")],
                [btn(f"Image {mark(s['img_verify'])}", "e:img_verify"),
                 btn("🧪 Test shortener", "test")]]
    elif page == "fsub":
        title = f"Force subscribe\n\nChannels: {len(s['fsub'])}"
        for ch in s["fsub"]:
            try:
                name = (await app.get_chat(ch)).title
            except Exception:
                name = str(ch)
            rows.append([btn(f"🗑 {name}", f"df:{ch}")])
        rows += [[btn("➕ Add channel", "e:fsub_add")],
                 [btn(f"Request mode {onoff(s['request_mode'])}", "g:request_mode:fsub")],
                 [btn(f"Join image {mark(s['img_fsub'])}", "e:img_fsub")]]
    elif page == "story":
        title = f"Story channels\n\nPress a story to delete it.\nButtons per post: {s['post_limit']}"
        rows = [[btn(f"🗑 {t['name']}", f"dt:{i}")] for i, t in enumerate(await stories())]
        rows += [[btn("➕ Add story", "e:t_add")],
                 [btn(("✅ " if s["post_limit"] == n else "") + f"{n} buttons", f"l:{n}") for n in (5, 10)]]
    elif page == "files":
        title = "File settings"
        rows = [[btn(f"Auto delete: {s['auto_delete']}m", "e:auto_delete")],
                [btn(f"Permanent link {onoff(s['permanent'])}", "g:permanent:files")],
                [btn(f"Auto continue {onoff(s['redirect'])}", "g:redirect:files")],
                [btn(f"Page timer: {s['redirect_timer']}s", "e:redirect_timer")],
                [btn(f"Web URL {'✅ custom' if s['web_url'] else '🌐 Render'}", "e:web_url")],
                [btn(f"Redirect bot {'@' + s['perm_bot'] if s['perm_bot'] else '🤖 running bot'}", "e:perm_bot")],
                [btn(f"Sponsor channel {mark(s['sponsor'])}", "e:sponsor")],
                [btn(f"Protect content {onoff(s['protect'])}", "g:protect:files")],
                [btn(f"Auto link {onoff(s['auto_link'])}", "g:auto_link:files")]]
    elif page == "other":
        title = "Other settings"
        rows = [[btn(f"Log channel {mark(s['log_channel'])}", "e:log_channel")],
                [btn(f"Start image {mark(s['img_start'])}", "e:img_start")],
                [btn(f"About image {mark(s['img_about'])}", "e:img_about")]]
    elif page == "stats":
        title = "Stats\n\n" + await stats_text()
    if page != "main":
        rows.append([btn("🔙 Back", "p:main")])
    return f"<b>{sc(title)}</b>", IM(rows)
