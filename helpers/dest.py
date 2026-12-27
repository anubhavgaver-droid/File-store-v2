"""Where a story is posted: a channel, a group, or one topic of a group."""
import re


def parse_dest(text):
    """'-100123', '-100123 45', '@name', or a t.me link -> (chat, topic or None)."""
    text = (text or "").strip()
    x = re.match(r"(?:https?://)?t\.me/c/(\d+)(?:/(\d+))?(?:/\d+)?/?(?:\?.*)?$", text)
    if x:
        chat, topic = int("-100" + x[1]), x[2]
    elif x := re.match(r"(?:https?://)?t\.me/([A-Za-z]\w{3,})(?:/(\d+))?(?:/\d+)?/?(?:\?.*)?$", text):
        chat, topic = x[1], x[2]
    elif x := re.match(r"(-100\d+|@\w{4,})(?:[\s:/_]+(\d+))?$", text):
        chat, topic = x[1], x[2]
        chat = int(chat) if chat.startswith("-") else chat[1:]
    else:
        raise ValueError("unknown destination")
    topic = int(topic) if topic else None
    return chat, (None if topic == 1 else topic)  # topic 1 is "General"
