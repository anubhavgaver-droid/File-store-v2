from pyrogram import Client, enums

from config import API_ID, API_HASH, BOT_TOKEN

app = Client("filestore", api_id=API_ID, api_hash=API_HASH, bot_token=BOT_TOKEN,
             parse_mode=enums.ParseMode.HTML, plugins=dict(root="plugins"))
