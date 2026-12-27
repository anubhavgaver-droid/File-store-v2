import asyncio
import html
import os
import re
from datetime import datetime

from aiohttp import web
from pyrogram import idle

from client import app
from database import cfg
from helpers.utils import log, VERSION
from helpers.verify import IST
from helpers.webpage import closed_page, redirect_page


async def health(_):
    return web.Response(text="Bot is running")


def brand(s):
    """The name shown on the page: the Redirect bot, otherwise the running bot's name."""
    if s["perm_bot"]:
        return "@" + s["perm_bot"].lstrip("@")
    return app.me.first_name if app.me else "File Store"


async def home(_):
    """The server's front page: the same page, with an 'Open bot' button (no countdown)."""
    s = await cfg()
    bot = (s["perm_bot"] or "").lstrip("@") or (app.me.username if app.me else "")
    if not bot:
        return web.Response(text="Bot is running")
    page = redirect_page(f"https://t.me/{bot}", f"tg://resolve?domain={bot}", 0, name=brand(s), auto=False,
                         title="Welcome", sub="Tap the button to open the bot in Telegram.", button="Open bot")
    return web.Response(text=page, content_type="text/html")


async def open_link(request):
    """Permanent link: opens the bot that is running now. Works only while 'Permanent link' is ON.
    Auto continue ON (default): the page counts down 'Page timer' seconds and continues by itself (0 seconds = no page,
    straight to Telegram). Auto continue OFF: the page waits for the Continue button."""
    payload = request.match_info["payload"]
    if not re.fullmatch(r"[A-Za-z0-9_-]{1,64}", payload):
        raise web.HTTPNotFound()
    s = await cfg()
    if not s["permanent"]:
        return web.Response(text=closed_page(), status=404, content_type="text/html")
    # the bot named in 'Redirect bot', otherwise whichever bot is running now (so a NEW bot on the same server
    # takes over every old permanent link)
    bot = (s["perm_bot"] or "").lstrip("@") or (app.me.username if app.me else "")
    if not bot:
        return web.Response(text="Starting, try again in a few seconds.", status=503)
    url, secs, auto = f"https://t.me/{bot}?start={payload}", int(s["redirect_timer"] or 0), bool(s["redirect"])
    if auto and secs == 0:
        raise web.HTTPFound(url)
    page = redirect_page(url, f"tg://resolve?domain={bot}&start={payload}", secs, name=brand(s), auto=auto)
    return web.Response(text=page, content_type="text/html")


async def main():
    server = web.Application()
    server.router.add_get("/", home)
    server.router.add_get("/health", health)
    server.router.add_get("/f/{payload}", open_link)
    runner = web.AppRunner(server)
    await runner.setup()
    port = int(os.getenv("PORT", "10000"))
    await web.TCPSite(runner, "0.0.0.0", port).start()
    print("Web server on port", port, flush=True)

    await app.start()
    print("Bot started:", app.me.username, flush=True)
    now = datetime.now(IST).strftime("%d-%m-%Y %I:%M:%S %p")
    await log(f"#BotStart\n\nBot: {app.me.first_name} (@{app.me.username})\n"
              f"Version: {VERSION}\nTime: {now}\nTime zone: Asia/Kolkata")
    await idle()
    await app.stop()
    await runner.cleanup()


# Kurigram's app.run() takes no coroutine, so run main() on the client's own event loop
loop = getattr(app, "loop", None) or asyncio.get_event_loop()
loop.run_until_complete(main())
