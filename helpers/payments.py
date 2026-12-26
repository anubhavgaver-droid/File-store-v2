import asyncio, email, html, imaplib, re, time
from email.utils import parseaddr
from io import BytesIO
from urllib.parse import quote

import segno


def upi_qr(upi_id, name, amount, order):
    uri = f"upi://pay?pa={quote(upi_id, safe='@')}&pn={quote(name)}&am={amount:.2f}&cu=INR&tn={order}"
    buf = BytesIO()
    segno.make(uri, error="m").save(buf, kind="png", scale=10, border=3)
    buf.name = "qr.png"
    buf.seek(0)
    return buf


def body_text(msg):
    text = []
    for part in msg.walk():
        if part.get_content_type() in ("text/plain", "text/html"):
            data = part.get_payload(decode=True) or b""
            text.append(data.decode(part.get_content_charset() or "utf-8", "ignore"))
    text = re.sub(r"(?is)<(style|script).*?</\1>|<[^>]+>", " ", " ".join(text))
    return " ".join(html.unescape(text).split())


def genuine(msg, sender):
    """Sender must match and the mail server must have authenticated it (blocks fake mails)."""
    sender = sender.lower()
    if parseaddr(msg.get("From", ""))[1].lower() != sender:
        return False
    auth = " ".join(str(msg.get("Authentication-Results", "")).lower().split())
    if not auth.startswith("mx.google.com"):
        return False
    domain = re.escape(sender.split("@")[-1])
    return bool(re.search(rf"dmarc=pass [^;]*header\.from={domain}(?![\w.-])", auth)
                or re.search(rf"dkim=pass header\.i=@{domain}(?![\w.-])", auth))


def paid_amount(text):
    if not re.search(r"\b(received|credited)\b", text, re.I):
        return None
    x = re.search(r"(?:₹|\brs\.?|\binr)\s*([\d,]+(?:\.\d{1,2})?)", text, re.I)
    return float(x[1].replace(",", "")) if x else None


def _search(user, password, sender, amount, since, until, utr=None):
    found = []
    box = imaplib.IMAP4_SSL("imap.gmail.com", timeout=30)
    try:
        box.login(user, password.replace(" ", ""))
        box.select("INBOX", readonly=True)
        day = time.strftime("%d-%b-%Y", time.gmtime(since - 86400))
        _, data = box.search(None, f'(FROM "{sender}" SINCE {day})')
        for num in reversed(data[0].split()[-25:]):
            _, res = box.fetch(num, "(INTERNALDATE BODY.PEEK[])")
            meta, raw = res[0]
            stamp = imaplib.Internaldate2tuple(meta)
            if not stamp or not since - 30 <= time.mktime(stamp) <= until:
                continue
            msg = email.message_from_bytes(raw)
            text = body_text(msg)
            if utr and utr not in text:
                continue
            got = paid_amount(text)
            if genuine(msg, sender) and got is not None and abs(got - amount) < 0.001:
                found.append(msg.get("Message-ID") or f"{since}-{num}")
    finally:
        box.logout()
    return found


async def find_payment(s, amount, since, until, utr=None):
    return await asyncio.to_thread(_search, s["mail_user"], s["mail_pass"], s["mail_from"], amount, since, until, utr)


def _login(user, password):
    box = imaplib.IMAP4_SSL("imap.gmail.com", timeout=30)
    box.login(user, password.replace(" ", ""))
    box.logout()


async def check_login(s):
    await asyncio.to_thread(_login, s["mail_user"], s["mail_pass"])
