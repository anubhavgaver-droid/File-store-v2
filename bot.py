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


async def health(_):
    return web.Response(text="Bot is running")


async def open_link(request):
    """Permanent link: always points to the bot that is running now."""
    payload = request.match_info["payload"]
    if not re.fullmatch(r"[A-Za-z0-9_-]{1,64}", payload):
        raise web.HTTPNotFound()
    s = await cfg()
    # the bot named in 'Redirect bot', otherwise whichever bot is running now (so a NEW bot on the same server
    # takes over every old permanent link)
    bot = (s["perm_bot"] or "").lstrip("@") or (app.me.username if app.me else "")
    if not bot:
        return web.Response(text="Starting, try again in a few seconds.", status=503)
    url = f"https://t.me/{bot}?start={payload}"
    if s["redirect"]:
        raise web.HTTPFound(url)
    page = ('<meta name="viewport" content="width=device-width,initial-scale=1">'
            '<body style="font-family:sans-serif;text-align:center;padding-top:30vh">'
            f'<a href="{html.escape(url)}" style="padding:14px 28px;background:#229ED9;color:#fff;'
            'border-radius:8px;text-decoration:none">Open in Telegram</a></body>')
    return web.Response(text=page, content_type="text/html")


async def main():
    server = web.Application()
    server.router.add_get("/", health)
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
