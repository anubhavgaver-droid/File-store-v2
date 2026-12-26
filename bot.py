import os
from datetime import datetime

from aiohttp import web
from pyrogram import idle

from client import app
from helpers.utils import log, VERSION
from helpers.verify import IST


async def health(_):
    return web.Response(text="Bot is running")


async def main():
    server = web.Application()
    server.router.add_get("/", health)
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
