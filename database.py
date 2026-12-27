import os

from motor.motor_asyncio import AsyncIOMotorClient
from config import MONGO_URL


db = AsyncIOMotorClient(MONGO_URL)[os.getenv("DB_NAME", "filestore_x")]

DEFAULTS = dict(fsub=[], permanent=False, redirect=True, redirect_timer=5, web_url="", perm_bot="", premium=False, plans=[[7, 29], [30, 99], [90, 249]], upi_id="", upi_name="",
                auto_pay=False, mail_user="", mail_pass="", mail_from="", sponsor="", sponsor_name="", request_mode=True, verify=False, steps=1, t1=360, t2=360, t3=1440, short_domain="",
                short_api="", tutorial="", min_wait=40, auto_delete=0, protect=False,
                auto_link=True, post_limit=10, log_channel=0, img_start="",
                img_verify="", img_fsub="", img_about="")

def clean_plans(raw):
    """Return [[days, price], ...] as numbers, whatever format was saved. Bad entries are skipped."""
    plans = {}
    for item in (raw.items() if isinstance(raw, dict) else raw or []):
        try:
            days, price = item
            plans[int(days)] = int(float(price))
        except (TypeError, ValueError):
            continue
    return sorted([d, p] for d, p in plans.items())


async def cfg():
    s = {**DEFAULTS, **(await db.settings.find_one({"_id": "main"}) or {})}
    s["plans"] = clean_plans(s["plans"])
    return s


async def set_cfg(key, val):
    await db.settings.update_one({"_id": "main"}, {"$set": {key: val}}, upsert=True)
