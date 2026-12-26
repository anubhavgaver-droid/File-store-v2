import os

API_ID = int(os.getenv("API_ID", "0"))
API_HASH = os.getenv("API_HASH", "")
BOT_TOKEN = os.getenv("BOT_TOKEN", "")
MONGO_URL = os.getenv("MONGO_URL", "")
DB_CHANNEL = int(os.getenv("DB_CHANNEL", "-1000000000000"))
ADMINS = [int(x) for x in os.getenv("ADMINS", "0").split()]
