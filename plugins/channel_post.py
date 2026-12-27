import asyncio, re, unicodedata

from pyrogram import Client, filters, enums
from pyrogram.types import InlineKeyboardMarkup as IM

from client import app
from config import DB_CHANNEL
from database import db
from helpers.utils import sc, btn, VERSION
from helpers.publisher import publish
from helpers.state import auto

HEAD = re.compile(r"^(.+?)[\s:|,\-]+(?:(?:episodes?|eps?|एपिसोड)\.?\s*)?(\d+)\s*(?:-|–|—|−|to|minus|से)\s*"
                  r"(?:(?:episodes?|eps?)\.?\s*)?(\d+)\W*$", re.I)


def key(name):
    """Compare story names ignoring case, extra spaces, symbols and a trailing 'ep'."""
    name = unicodedata.normalize("NFKC", name).casefold()
    name = "".join(c if unicodedata.category(c)[0] in "LMN" else " " for c in name)
    words = name.split()
    if len(words) > 1 and words[-1] in ("ep", "eps", "episode", "episodes"):
        words.pop()
    return " ".join(words)


@Client.on_message(filters.chat(DB_CHANNEL) & filters.incoming)
async def db_channel(_, m):
    text = (m.text or "").strip()
    command = text.casefold().strip(" .!/")
    head = HEAD.match(text)
    if command == "status":
        lines = [f"Code version: {VERSION}"]
        async for s in db.targets.find():
            try:
                chat = await app.get_chat(s["chat"])
                me = await app.get_chat_member(s["chat"], "me")
                if chat.type == enums.ChatType.CHANNEL:
                    ok = me.privileges and me.privileges.can_post_messages and me.privileges.can_edit_messages
                else:  # groups and topics
                    ok = me.privileges is not None
                lines.append(f"• {s['name']} → {chat.title}{' (topic ' + str(s['topic']) + ')' if s.get('topic') else ''}: {'OK' if ok else 'make me admin with post and edit permission'}")
            except Exception as e:
                lines.append(f"• {s['name']} → {s['chat']}: {type(e).__name__}")
        return await m.reply("\n".join(lines))
    if head:
        items = [t async for t in db.targets.find()]
        t = next((t for t in items if key(t["name"]) == key(head[1])), None)
        if t:
            auto.clear()
            auto.update(t=t, a=int(head[2]), b=int(head[3]), ids=[])
            await m.reply(sc("Started: ") + t["name"] + sc("\nSend files, then write done."))
        else:
            saved = "\n".join(f"• {x['name']}" for x in items) or sc("none")
            await m.reply(sc("Story not found: ") + head[1] + sc("\nSaved stories:\n") + saved)
    elif command == "done":
        if "ids" not in auto:
            return await m.reply(sc("Not started. First send: Story Name 1-10"))
        await asyncio.sleep(3)
        need, got = auto["b"] - auto["a"] + 1, len(auto["ids"])
        if not got:
            return await m.reply(sc("No files received. Send files, then done."))
        if need != got:
            auto["confirm"] = True
            return await m.reply(sc("Expected {a} files, got {b}. Post anyway?").format(a=need, b=got),
                                 reply_markup=IM([[btn("Yes", "auto:yes"), btn("No", "auto:no")]]))
        await publish()
    elif command == "cancel":
        auto.clear()
    elif "ids" in auto and not m.service:
        auto["ids"].append(m.id)
