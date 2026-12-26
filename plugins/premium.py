import asyncio, re, secrets, time
from datetime import datetime

from pyrogram import Client, filters, StopPropagation
from pyrogram.types import InlineKeyboardMarkup as IM

from client import app
from config import ADMINS
from database import db, cfg, set_cfg
from helpers.utils import sc, btn, show, log
from helpers.state import state
from helpers.verify import IST
from helpers.payments import upi_qr, find_payment, check_login

ORDER_TIME = 15 * 60
tasks = set()
order_lock = asyncio.Lock()
HINTS = dict(upi_id="Send your UPI ID.", upi_name="Send the payee name shown to users.",
             mail_user="Send the mail address.", mail_pass="Send the app password. It will be deleted.",
             mail_from="Send the exact sender address of the payment alert mails.",
             plan="Send days and price, like: 30 99", give="Send user id and days, like: 12345 30 (0 removes).")


def when(ts):
    return datetime.fromtimestamp(ts, IST).strftime("%d-%m-%Y %I:%M %p")


def auto_ready(s):
    return s["auto_pay"] and s["mail_user"] and s["mail_pass"] and s["mail_from"]


async def grant(uid, days):
    u = await db.users.find_one({"_id": uid}) or {}
    until = max(time.time(), u.get("premium_until", 0)) + days * 86400 if days else 0
    await db.users.update_one({"_id": uid}, {"$set": {"premium_until": until}}, upsert=True)
    text = sc("💎 Premium active till ") + when(until) if days else sc("Your premium was removed.")
    try:
        await app.send_message(uid, text)
    except Exception as e:
        print("premium:", e)


async def approve(order, how):
    res = await db.orders.update_one({"_id": order["_id"], "status": {"$in": ["pending", "review"]}},
                                     {"$set": {"status": "paid"}})
    if not res.modified_count:
        return False
    await grant(order["uid"], order["days"])
    await log(f"#Premium\nUser: <code>{order['uid']}</code>\nDays: {order['days']}\n"
              f"Amount: ₹{order['amount']:.2f}\nOrder: {order['_id']}\nBy: {how}")
    return True


async def try_auto(oid, utr=None):
    order = await db.orders.find_one({"_id": oid})
    if not order or order["status"] != "pending":
        return bool(order and order["status"] == "paid")
    if order.get("contested") and not utr:
        return False
    for mail in await find_payment(await cfg(), order["amount"], order["at"], order["at"] + ORDER_TIME + 120, utr):
        try:
            await db.used.insert_one({"_id": mail, "order": oid})  # one payment, one order
        except Exception:
            continue
        return await approve(order, "auto")
    return False


async def watch(oid):
    for _ in range(ORDER_TIME // 20):
        await asyncio.sleep(20)
        try:
            order = await db.orders.find_one({"_id": oid})
            if order["status"] != "pending" or await try_auto(oid):
                return
        except Exception as e:
            print("watch:", type(e).__name__, e)


async def new_order(uid, days, price, auto):
    async with order_lock:
        # a buyer has one open order at a time
        await db.orders.update_many({"uid": uid, "status": "pending"}, {"$set": {"status": "cancelled"}})
        order = {"_id": "OD" + secrets.token_hex(4).upper(), "uid": uid, "days": days,
                 "amount": float(price), "at": time.time(), "status": "pending", "contested": False}
        # two open orders of the same amount: both buyers must prove payment with the UTR
        same = {"amount": order["amount"], "status": {"$in": ["pending", "review"]},
                "at": {"$gt": time.time() - ORDER_TIME}}
        if auto and await db.orders.find_one(same):
            await db.orders.update_many(same, {"$set": {"contested": True}})
            order["contested"] = True
        await db.orders.insert_one(order)
        return order


async def admin_page(s):
    onoff = lambda v: "✅ on" if v else "❌ off"
    mark = lambda v: "✅" if v else "➕"
    rows = [[btn(f"Premium {onoff(s['premium'])}", "pm:t:premium")]]
    rows += [[btn(f"🗑 {d} days - ₹{p}", f"pm:del:{d}")] for d, p in s["plans"]]
    rows += [[btn("➕ Add plan", "pm:e:plan"), btn("🎁 Give premium", "pm:e:give")],
             [btn(f"{mark(s['upi_id'])} UPI ID", "pm:e:upi_id"), btn(f"{mark(s['upi_name'])} Payee name", "pm:e:upi_name")],
             [btn(f"Auto verify {onoff(s['auto_pay'])}", "pm:t:auto_pay")],
             [btn(f"{mark(s['mail_user'])} Mail ID", "pm:e:mail_user"), btn(f"{mark(s['mail_pass'])} App password", "pm:e:mail_pass")],
             [btn(f"{mark(s['mail_from'])} Alert sender", "pm:e:mail_from"), btn("🧪 Test login", "pm:test")],
             [btn("👥 Premium users", "pm:users"), btn("🔙 Back", "p:main")]]
    return sc("<b>Premium settings</b>\n\nPress a plan to delete it."), IM(rows)


@Client.on_callback_query(filters.regex(r"^pm:"), group=-1)
async def premium_buttons(_, q):
    await handle(q)
    raise StopPropagation


async def handle(q):
    uid, s = q.from_user.id, await cfg()
    parts = q.data.split(":")
    action, arg = parts[1], parts[2] if len(parts) > 2 else ""
    back = IM([[btn("🔙 Back", "pm:shop")]])
    if action == "shop":
        await q.answer()
        u = await db.users.find_one({"_id": uid}) or {}
        text = sc("<b>💎 Premium</b>\n\n• No verification\n• No channel join\n• No sponsor buttons\n• Files are not auto deleted")
        if u.get("premium_until", 0) > time.time():
            text += sc("\n\nActive till ") + when(u["premium_until"])
        rows = [[btn(f"{d} days - ₹{p}", f"pm:buy:{d}")] for d, p in s["plans"]] if s["premium"] and s["upi_id"] else []
        if not rows:
            text += sc("\n\nPlans are not available right now.")
        return await show(q, text, IM(rows + [[btn("🔙 Back", "home")]]))
    if action == "buy":
        price = dict(s["plans"]).get(int(arg))
        if price is None or not s["premium"] or not s["upi_id"]:
            return await q.answer(sc("Plan not available."), show_alert=True)
        auto = bool(auto_ready(s))
        order = await new_order(uid, int(arg), price, auto)
        await q.answer()
        oid = order["_id"]
        text = sc("<b>Secure payment</b>\n\nOrder: ") + f"<code>{oid}</code>" + sc("\nPay exactly: ") + \
            f"<b>₹{order['amount']:.2f}</b>\nUPI: <code>{s['upi_id']}</code>\n" + sc("Valid for 15 minutes.")
        rows = [[btn("✅ Verify payment", f"pm:check:{oid}")]] if auto else []
        rows += [[btn("📸 Send screenshot", f"pm:shot:{oid}")], [btn("❌ Cancel", f"pm:stop:{oid}")]]
        await app.send_photo(uid, upi_qr(s["upi_id"], s["upi_name"] or "Premium", order["amount"], oid),
                             caption=text, reply_markup=IM(rows))
        if auto:
            task = asyncio.create_task(watch(oid))
            tasks.add(task)
            task.add_done_callback(tasks.discard)
        return await q.message.delete()
    if action in ("check", "shot", "stop"):
        order = await db.orders.find_one({"_id": arg})
        if not order or order["uid"] != uid or order["status"] == "cancelled":
            return await q.answer(sc("Order closed."), show_alert=True)
        if order["status"] == "paid":
            return await q.answer(sc("Already activated."), show_alert=True)
        if action == "stop":
            await db.orders.update_one({"_id": arg, "status": "pending"}, {"$set": {"status": "cancelled"}})
            state.pop(uid, None)
            await q.answer(sc("Cancelled."))
            return await q.message.delete()
        if action == "shot":
            await q.answer()
            state[uid] = {"mode": "pm", "key": "shot", "order": arg}
            return await app.send_message(uid, sc("Send the payment screenshot now."))
        if order.get("contested"):
            await q.answer()
            state[uid] = {"mode": "pm", "key": "utr", "order": arg}
            return await app.send_message(uid, sc("Send the 12 digit UTR number of your payment."))
        await q.answer(sc("Checking payment..."))
        try:
            ok = await try_auto(arg)
        except Exception as e:
            await log(f"Payment check error: {type(e).__name__}")
            ok = False
        if not ok:
            await app.send_message(uid, sc("Payment not received yet. Try again in a minute, or send a screenshot."))
        return
    if uid not in ADMINS:
        return await q.answer()
    if action in ("ok", "no"):
        order = await db.orders.find_one({"_id": arg})
        if not order or order["status"] != "review":
            return await q.answer(sc("Already handled."), show_alert=True)
        await q.answer()
        if action == "ok":
            await approve(order, f"admin {uid}")
        else:
            await db.orders.update_one({"_id": arg}, {"$set": {"status": "rejected"}})
            await app.send_message(order["uid"], sc("Payment rejected. Contact the admin."))
        return await q.message.edit_reply_markup(IM([[btn("✅ Approved" if action == "ok" else "❌ Rejected", "pm:none")]]))
    if action == "e":
        await q.answer()
        state[uid] = {"mode": "pm", "key": arg}
        return await show(q, sc(HINTS[arg]), IM([[btn("❌ Cancel", "pm:admin")]]))
    if action == "test":
        try:
            await check_login(s)
            result = "Login OK"
        except Exception as e:
            result = f"Login failed: {type(e).__name__}"
        return await q.answer(result, show_alert=True)
    await q.answer()
    state.pop(uid, None)
    if action == "users":
        rows = [f"<code>{u['_id']}</code> - {when(u['premium_until'])}"
                async for u in db.users.find({"premium_until": {"$gt": time.time()}}).limit(50)]
        return await show(q, "\n".join(rows) or sc("No premium users."), IM([[btn("🔙 Back", "pm:admin")]]))
    if action == "t":
        await set_cfg(arg, not s[arg])
    elif action == "del":
        await set_cfg("plans", [p for p in s["plans"] if p[0] != int(arg)])
    await show(q, *await admin_page(await cfg()))


# admin input arrives through file_links.inbox, this handler is for users' screenshots
def waiting(_, __, m):
    st = state.get(m.from_user.id) if m.from_user else None
    return bool(st and st["mode"] == "pm" and m.from_user.id not in ADMINS
                and not (m.text or "").startswith("/"))


@Client.on_message(filters.private & filters.create(waiting), group=3)
async def premium_input(_, m):
    await safe_input(m)


async def safe_input(m):
    try:
        await read_input(m)
    except Exception as e:
        print("premium input:", repr(e))
        await m.reply(f"Error: {type(e).__name__}: {str(e)[:200]}", parse_mode=None)


async def read_input(m):
    uid, text = m.from_user.id, (m.text or "").strip()
    st = state[uid]
    key = st["key"]
    if key == "utr":
        if not re.fullmatch(r"\d{12}", text):
            return await m.reply(sc("Send the 12 digit UTR number, or /cancel."))
        state.pop(uid)
        try:
            ok = await try_auto(st["order"], text)
        except Exception as e:
            await log(f"Payment check error: {type(e).__name__}")
            ok = False
        return None if ok else await m.reply(sc("Payment not found. Press Verify to retry, or send a screenshot."))
    if key == "shot":
        if not m.photo:
            return await m.reply(sc("Send a photo of the payment."))
        state.pop(uid)
        res = await db.orders.update_one({"_id": st["order"], "status": "pending"}, {"$set": {"status": "review"}})
        if not res.modified_count:
            return await m.reply(sc("Order closed."))
        o = await db.orders.find_one({"_id": st["order"]})
        for admin_id in ADMINS:
            try:
                await app.send_photo(
                    admin_id, m.photo.file_id,
                    caption=f"Order {o['_id']}\nUser: {m.from_user.mention} <code>{uid}</code>\n"
                            f"Plan: {o['days']} days\nAmount: ₹{o['amount']:.2f}",
                    reply_markup=IM([[btn("✅ Approve", f"pm:ok:{o['_id']}"), btn("❌ Reject", f"pm:no:{o['_id']}")]]))
            except Exception as e:
                print("review:", e)
        return await m.reply(sc("Sent for review. You will be notified."))
    if uid not in ADMINS:
        return
    s = await cfg()
    try:
        if key == "plan":
            days, price = map(int, text.split())
            if days < 1 or price < 1:
                raise ValueError
            plans = dict(s["plans"])
            plans[days] = price
            await set_cfg("plans", sorted([d, p] for d, p in plans.items()))
        elif key == "give":
            target, days = map(int, text.split())
            await grant(target, days)
        else:
            if not text or (key == "upi_id" and "@" not in text) or (
                    key == "mail_from" and ("@" not in text or " " in text or '"' in text)):
                raise ValueError
            await set_cfg(key, text)
            if key == "mail_pass":
                await m.delete()
    except ValueError:
        return await app.send_message(uid, sc("Invalid value, send again or /cancel"))
    state.pop(uid, None)
    page, kb = await admin_page(await cfg())
    await app.send_message(uid, page, reply_markup=kb)
