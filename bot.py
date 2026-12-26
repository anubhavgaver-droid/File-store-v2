import os

from aiohttp import web
from pyrogram import idle

from client import app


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
    await idle()
    await app.stop()
    await runner.cleanup()


app.run(main())
