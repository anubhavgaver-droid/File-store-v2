"""Small differences between Pyrogram forks."""


def forwarded(m):
    """(channel/chat id, message id) of a forwarded message, else None."""
    origin = getattr(m, "forward_origin", None)
    chat = getattr(origin, "chat", None) or getattr(origin, "sender_chat", None) \
        or getattr(m, "forward_from_chat", None)
    if not chat:
        return None
    return chat.id, getattr(origin, "message_id", None) or getattr(m, "forward_from_message_id", None)
