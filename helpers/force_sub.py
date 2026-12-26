from pyrogram import Client, filters, enums
from pyrogram.errors import UserNotParticipant
from client import app
from database import db, cfg


async def missing_channels(uid, s):
    missing = []
    for ch in s["fsub"]:
        try:
            m = await app.get_chat_member(ch, uid)
            if m.status != enums.ChatMemberStatus.BANNED:
                continue
        except UserNotParticipant:
            pass
        except Exception as e:
            print("fsub:", e)
        if not (s["request_mode"] and await db.requests.find_one({"_id": f"{ch}:{uid}"})):
            missing.append(ch)
    return missing

async def invite(ch):
    mode = (await cfg())["request_mode"]
    key = f"{ch}:{mode}"
    doc = await db.invites.find_one({"_id": key})
    if not doc:
        link = await app.create_chat_invite_link(ch, creates_join_request=mode)
        doc = {"_id": key, "url": link.invite_link}
        await db.invites.insert_one(doc)
    return doc["url"]
