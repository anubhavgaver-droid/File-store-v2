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


async def home(_):
    """The server's front page: the built-in page with a button to the bot."""
    s = await cfg()
    bot = (s["perm_bot"] or "").lstrip("@") or (app.me.username if app.me else "")
    if not bot:
        return web.Response(text="Bot is running")
    return web.Response(text=redirect_page(f"https://t.me/{bot}", f"tg://resolve?domain={bot}", 0), content_type="text/html")


async def open_link(request):
    """Permanent link: opens the bot that is running now. Works only while 'Permanent link' is ON."""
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
    url = f"https://t.me/{bot}?start={payload}"
    if s["redirect"]:
        raise web.HTTPFound(url)
    page = redirect_page(url, f"tg://resolve?domain={bot}&start={payload}", s["redirect_timer"])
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


app.run(main())
