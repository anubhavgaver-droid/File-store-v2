"""The built-in pages (webapp/index.html), filled in by the bot."""
import html
import os

TEMPLATE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "webapp", "index.html")
FALLBACK = ('<meta name="viewport" content="width=device-width,initial-scale=1"><body style="font-family:sans-serif;'
            'text-align:center;padding-top:30vh"><a href="{{URL}}" style="padding:14px 28px;background:#229ED9;color:#fff;'
            'border-radius:8px;text-decoration:none">Open in Telegram</a></body>')


def redirect_page(url, app_url, seconds, name="File Store"):
    """`seconds` = countdown before Telegram opens by itself (0 = only the button). Everything is escaped."""
    try:
        with open(TEMPLATE, encoding="utf-8") as f:
            tpl = f.read()
    except OSError:
        tpl = FALLBACK
    seconds = max(0, min(int(seconds or 0), 60))
    return (tpl.replace("{{URL}}", html.escape(url, quote=True)).replace("{{APP}}", html.escape(app_url, quote=True))
            .replace("{{SECONDS}}", str(seconds)).replace("{{NAME}}", html.escape(name)))


def closed_page(name="File Store"):
    """Shown for a permanent link while 'Permanent link' is switched OFF."""
    return ('<!doctype html><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
            f'<title>{html.escape(name)}</title><body style="font-family:system-ui,sans-serif;background:#0b0d12;color:#eef1f6;'
            'text-align:center;padding:30vh 24px 0"><h2>This link is switched off</h2>'
            '<p style="color:#9aa4b5">The admin has turned permanent links off.</p></body>')
