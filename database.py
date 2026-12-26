from motor.motor_asyncio import AsyncIOMotorClient
from config import MONGO_URL


db = AsyncIOMotorClient(MONGO_URL).filestore

DEFAULTS = dict(fsub=[], premium=False, plans=[[7, 29], [30, 99], [90, 249]], upi_id="", upi_name="",
                auto_pay=False, mail_user="", mail_pass="", mail_from="", sponsor="", sponsor_name="", request_mode=True, verify=False, steps=1, t1=360, t2=360, t3=1440, short_domain="",
                short_api="", tutorial="", min_wait=40, auto_delete=0, protect=False,
                auto_link=True, post_limit=10, log_channel=0, img_start="",
                img_verify="", img_fsub="", img_about="")

async def cfg():
    return {**DEFAULTS, **(await db.settings.find_one({"_id": "main"}) or {})}

async def set_cfg(key, val):
    await db.settings.update_one({"_id": "main"}, {"$set": {key: val}}, upsert=True)
