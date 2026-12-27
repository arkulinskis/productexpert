"""A written review of the member's own case (#review), by the person who runs this app. Paid, with limited places, and OFF:
nobody sees it until the admin has filled in places, price, delivery days and the refund words, and switched it on
(Admin -> Written reviews).

Places
    `places` is how many reviews may be open at the same time. A reserved, paid or being-written review takes one; a delivered
    or refunded one gives it back. Two people can't get the last place: _reserve() writes the settings row inside its
    transaction, so two reservations at the same moment queue up and the second one counts again.
Paying
    Stripe Checkout, charged at once (not held: the work starts right away). The place is kept for 40 minutes, the payment page
    closes after 31. Back on #review/paid/<session> we ask Stripe. The same question is asked whenever the member or the admin
    opens the page, so no webhook is needed, and a lapsed reservation is only given away after Stripe has said it wasn't paid.
No Stripe key: the page only collects interest, and names no price.
The case: only its author and the admins can read it. The author can delete it at any time; what stays is that a payment
    happened (status, amount, day), which the accounts need.

status: draft, interest, reserved, paid, delivered, refunded
"""
import datetime as dt
import re
import time

import anvil.server
from anvil.tables import app_tables
import anvil.tables as tables

from . import common as C
from . import Learning as L
from . import Lifetime

SETTING = "review"
DEFAULTS = {"on": False, "places": 2, "price": None, "currency": "usd", "days": 7, "refund": "", "turn": 0}
PRICE_MIN, PRICE_MAX = 5, 2000
KEEP_MINUTES, PAGE_MINUTES = 40, 31
LIMITS = {"title": 140, "question": 600, "case_text": 15000}
TAKES_PLACE = ("reserved", "paid")
MAX_ROWS = 30


def settings():
    s = dict(DEFAULTS)
    saved = C.get_setting(SETTING) or {}
    if isinstance(saved, dict):
        s.update({k: v for k, v in saved.items() if k in DEFAULTS})
    return s


def _whole(v, low, high):
    """A whole number inside the limits, or None."""
    try:
        n = int(v)
    except (TypeError, ValueError, OverflowError):
        return None
    return n if low <= n <= high and not isinstance(v, bool) else None


def missing(s):
    """What the admin still has to fill in before it can be switched on."""
    out = []
    if _whole(s["places"], 1, 20) is None:
        out.append("places (1 to 20)")
    if _whole(s["price"], PRICE_MIN, PRICE_MAX) is None:
        out.append("a price ($%d to $%d)" % (PRICE_MIN, PRICE_MAX))
    if _whole(s["days"], 1, 60) is None:
        out.append("delivery days (1 to 60)")
    if len(s["refund"] or "") < 20:
        out.append("the refund words")
    return out


def is_on(s=None):
    s = s or settings()
    return bool(s["on"]) and not missing(s)


def _taken():
    return sum(len(app_tables.case_reviews.search(status=x)) for x in TAKES_PLACE)


def offer(s=None):
    """What anyone may know. {"on": False} hides the page; pay = False means there is no Stripe key: interest only, no price."""
    s = s or settings()
    if not is_on(s):
        return {"on": False}
    pay = bool(Lifetime.stripe_key())
    out = {"on": True, "pay": pay, "days": s["days"], "refund": s["refund"]}
    if pay:
        out.update(price=s["price"], currency=s["currency"].upper(), places=s["places"], left=max(0, s["places"] - _taken()), test=Lifetime.test_mode())
    return out


def _public(r):
    return {"id": r.get_id(), "status": r["status"], "title": r["title"] or "", "question": r["question"] or "", "case_text": r["case_text"] or "", "price": r["price"], "currency": (r["currency"] or "").upper(),
            "due": C.iso(r["due"]), "paid_at": C.iso(r["paid_at"]), "review": r["review"] or "", "delivered": C.iso(r["delivered"]), "created": C.iso(r["created"]), "updated": C.iso(r["updated"])}


def _own(review_id, me):
    r = C.row_by_id(app_tables.case_reviews, review_id)
    return r if r is not None and r["user"] == me else None


# ------------------------------------------------------------------------------------------------------ asking Stripe
def _ask_stripe(session_id):
    """The Checkout Session, or None when Stripe can't be asked just now."""
    if not session_id or not Lifetime.stripe_key():
        return None
    try:
        r = Lifetime._stripe("checkout/sessions/" + session_id, method="GET")
    except Exception as e:
        print("Review: Stripe could not be asked: %r" % (e,))
        return None
    return r if isinstance(r, dict) else None


def _is_paid(session, r):
    return (session.get("metadata") or {}).get("review") == "1" and session.get("payment_status") == "paid" and session.get("amount_total") == int(r["price"] or 0) * 100


@tables.in_transaction
def _mark_paid(review_id, session):
    """Paid, once. The place it holds stays taken until the review is delivered."""
    r = app_tables.case_reviews.get_by_id(review_id)
    assert r is not None
    if r["status"] in ("paid", "delivered", "refunded"):
        return r
    r.update(status="paid", paid_at=C.now(), payment_intent=C.text(session.get("payment_intent"), 120) or None, due=C.now().date() + dt.timedelta(days=int(r["days"] or 7)), reserved_until=None, updated=C.now())
    return r


@tables.in_transaction
def _let_go(review_id, session_id):
    """Give the place back, unless something else has happened to the row since we asked."""
    r = app_tables.case_reviews.get_by_id(review_id)
    assert r is not None
    if r["status"] == "reserved" and r["session"] == session_id:
        r.update(status="draft", session=None, reserved_until=None, updated=C.now())


def _check(r):
    """Bring one reservation up to date with Stripe. Safe to call at any time."""
    if r["status"] != "reserved":
        return
    rid, sid = r.get_id(), r["session"]
    lapsed = r["reserved_until"] is not None and r["reserved_until"] < C.now()
    if not sid:
        if lapsed:
            _let_go(rid, None)
        return
    s = _ask_stripe(sid)
    if s is None:
        return
    if _is_paid(s, r):
        _mark_paid(rid, s)
    elif s.get("status") == "expired":
        _let_go(rid, sid)
    elif lapsed and s.get("status") == "open":
        try:
            Lifetime._stripe("checkout/sessions/%s/expire" % sid)
        except Exception as e:   # paid in this very second, or Stripe is away: keep the place and ask again next time
            print("Review: could not close a payment page: %r" % (e,))
            return
        _let_go(rid, sid)


def _check_all():
    for r in list(app_tables.case_reviews.search(status="reserved")):
        if r["reserved_until"] is None or r["reserved_until"] < C.now():
            _check(r)


# ------------------------------------------------------------------------------------------------------------ the member
@anvil.server.callable
def get_review():
    """The offer, and the member's own cases. Nobody else's: not even that there are any."""
    me = C.me()
    out = offer()
    out.update(signed_in=me is not None, items=[])
    if me is not None:
        mine = list(app_tables.case_reviews.search(tables.order_by("created", ascending=False), user=me))
        for r in mine:
            _check(r)
        out["items"] = [_public(r) for r in app_tables.case_reviews.search(tables.order_by("created", ascending=False), user=me)]
        if out["on"] and mine:
            out.update(offer())
    return C.ok(**out)


@anvil.server.callable(require_user=True)
@tables.in_transaction
def save_review_case(review_id, title, question, case_text):
    """Write or change a case, before it is paid for. Without a Stripe key it counts as interest."""
    me = C.require_user()
    if not is_on():
        return C.fail("Written reviews aren't open at the moment.")
    vals = {"title": C.text(title, LIMITS["title"]), "question": C.text(question, LIMITS["question"], multiline=True), "case_text": C.text(case_text, LIMITS["case_text"], multiline=True)}
    if len(vals["title"]) < 3:
        return C.fail("Give the case a title.")
    if len(vals["question"]) < 15:
        return C.fail("What do you want to know about it? One question gives you a better review than \u201cany thoughts\u201d.")
    if len(vals["case_text"]) < 300:
        return C.fail("There is too little to read yet. About half a page is the least a reviewer needs.")
    state = "draft" if Lifetime.stripe_key() else "interest"
    if review_id:
        row = _own(review_id, me)
        if row is None:
            return C.fail("That case isn't yours, or it was deleted.")
        if row["status"] not in ("draft", "interest"):
            return C.fail("The review has started, so the case can't change any more.")
        row.update(status=state, updated=C.now(), **vals)
        return C.ok(item=_public(row))
    if C.rate_limited("review_case", 10, 3600):
        return C.fail("That's a lot of cases in one hour. Come back later.")
    if len(app_tables.case_reviews.search(user=me)) >= MAX_ROWS:
        return C.fail("You have %d cases here. Delete one first." % MAX_ROWS)
    row = app_tables.case_reviews.add_row(user=me, status=state, price=None, currency=None, days=None, reserved_until=None, session=None, payment_intent=None, paid_at=None, due=None, review=None, delivered=None,
                                          created=C.now(), updated=C.now(), **vals)
    return C.ok(item=_public(row))


@tables.in_transaction
def _reserve(review_id, me):
    """Take a place for this case. -> (row, None) or (None, why not)."""
    lock = app_tables.app_settings.get(key=SETTING)
    s = settings()
    if lock is None or not is_on(s):
        return None, "Written reviews aren't open at the moment."
    lock["value"] = dict(s, turn=(int(s["turn"] or 0) + 1) % 1000000)   # the write that makes two reservations at once queue up
    row = _own(review_id, me)
    if row is None:
        return None, "That case isn't yours, or it was deleted."
    if row["status"] not in ("draft", "interest"):
        return None, "This case has a place already."
    if len(row["case_text"] or "") < 300:
        return None, "Write the case first."
    if len(app_tables.case_reviews.search(user=me, status="reserved")) + len(app_tables.case_reviews.search(user=me, status="paid")) > 0:
        return None, "You have a review open already. When it is delivered, you can ask for the next one."
    if _taken() >= int(s["places"]):
        return None, "All places are taken just now. A place comes free when a review is delivered: your case is kept, so look in again."
    row.update(status="reserved", price=int(s["price"]), currency=s["currency"], days=int(s["days"]), session=None, reserved_until=C.now() + dt.timedelta(minutes=KEEP_MINUTES), updated=C.now())
    return row, None


@tables.in_transaction
def _keep_session(review_id, session_id):
    r = app_tables.case_reviews.get_by_id(review_id)
    assert r is not None
    if r["status"] == "reserved" and not r["session"]:
        r["session"] = session_id
        return True
    return False


@anvil.server.callable(require_user=True)
def review_checkout(review_id):
    """{url}: Stripe's payment page for this case. Takes a place first."""
    me = C.require_user()
    row = _own(review_id, me)
    if row is None:
        return C.fail("That case isn't yours, or it was deleted.")
    if not Lifetime.stripe_key():
        return C.fail("Paying isn't possible yet. Your case is noted.")
    if C.rate_limited("review_pay", 12, 3600):
        return C.fail("That's a lot of tries. Come back in an hour; your case is kept.")
    if row["status"] == "reserved":
        s = _ask_stripe(row["session"]) if row["session"] else None
        if s is not None and s.get("status") == "open" and str(s.get("url") or "").startswith("https://"):
            return C.ok(url=s["url"])
        _check(row)
        row = _own(review_id, me)
        if row is None or row["status"] != "draft":
            return C.fail("This case has a place already. Load the page again to see where it stands.")
    _check_all()
    row, why = _reserve(review_id, me)
    if row is None:
        return C.fail(why)
    origin = (anvil.server.get_app_origin() or "").rstrip("/")
    ref = Lifetime.user_ref(me)
    fields = [("mode", "payment"), ("success_url", origin + "/#review/paid/{CHECKOUT_SESSION_ID}"), ("cancel_url", origin + "/#review"), ("client_reference_id", ref), ("customer_email", me["email"] or ""),
              ("payment_method_types[0]", "card"), ("expires_at", str(int(time.time()) + PAGE_MINUTES * 60)), ("line_items[0][quantity]", "1"), ("line_items[0][price_data][currency]", row["currency"]),
              ("line_items[0][price_data][unit_amount]", str(int(row["price"]) * 100)), ("line_items[0][price_data][product_data][name]", "%s: written review of one case" % Lifetime.app_name()),
              ("line_items[0][price_data][product_data][description]", "Written by the person who runs the app, within %d days." % int(row["days"])),
              ("payment_intent_data[description]", "%s written review" % Lifetime.app_name()), ("payment_intent_data[metadata][review]", "1"), ("metadata[review]", "1"), ("metadata[case]", re.sub(r"[^0-9]+", "_", review_id).strip("_"))]
    try:
        s = Lifetime._stripe("checkout/sessions", fields)
    except Exception as e:
        print("Review checkout failed: %r" % (e,))
        s = {}
    url, sid = (str(s.get("url") or ""), str(s.get("id") or "")) if isinstance(s, dict) else ("", "")
    if not url.startswith("https://") or not sid:
        _let_go(review_id, None)
        return C.fail("We couldn't reach the payment page, so your place was given back. Try again in a minute.")
    if not _keep_session(review_id, sid):
        return C.fail("Something else happened to this case meanwhile. Load the page again.")
    return C.ok(url=url)


@anvil.server.callable(require_user=True)
def review_confirm(session_id):
    """Back from Stripe. We ask Stripe itself; the address in the browser proves nothing."""
    me = C.require_user()
    sid = C.text(session_id, 200)
    if not re.fullmatch(r"cs_(live|test)_\w+", sid):
        return C.fail("That payment link isn't valid.")
    row = app_tables.case_reviews.get(session=sid, user=me)
    if row is None:
        return C.fail("That payment link isn't valid.")
    _check(row)
    row = _own(row.get_id(), me)
    if row is None or row["status"] == "reserved" or row["status"] == "draft":
        return C.fail("Stripe hasn't confirmed this payment yet. Load the page again in a minute; your place is kept.")
    return C.ok(item=_public(row))


@anvil.server.callable(require_user=True)
@tables.in_transaction
def delete_review_case(review_id):
    """The case goes at once. If money changed hands, a line without any of the text stays for the accounts."""
    me = C.require_user()
    row = _own(review_id, me)
    if row is None:
        return C.fail("That case isn't yours, or it was deleted.")
    if row["status"] == "reserved":
        return C.fail("You are paying for this one right now. Wait until the payment page has closed, or finish paying.")
    if row["status"] in ("draft", "interest"):
        row.delete()
        return C.ok(gone=True)
    row.update(title="", question="", case_text="", review="", updated=C.now())
    return C.ok(gone=False)


# --------------------------------------------------------------------------------------------------------------- admin
def _admin_row(r):
    u = C.live_user(r["user"])
    return dict(_public(r), who=C.typed_name(u), email=u["email"] if u is not None else "")


@anvil.server.callable(require_user=True)
def admin_reviews():
    C.require_admin()
    _check_all()
    s = settings()
    order = {"paid": 0, "reserved": 1, "interest": 2, "delivered": 3, "refunded": 4}
    rows = [r for r in app_tables.case_reviews.search(tables.order_by("created", ascending=False)) if r["status"] != "draft"]   # a draft is still the member's own business
    rows.sort(key=lambda r: order.get(r["status"], 9))
    return {"settings": {k: s[k] for k in ("on", "places", "price", "days", "refund")}, "missing": missing(s), "key_set": bool(Lifetime.stripe_key()), "test": Lifetime.test_mode(), "taken": _taken(), "live": is_on(s), "items": [_admin_row(r) for r in rows[:200]]}


@anvil.server.callable(require_user=True)
@tables.in_transaction
def admin_review_settings(changes):
    C.require_admin()
    if not isinstance(changes, dict):
        return C.fail("Nothing to save.")
    s = settings()
    for key, low, high, word in (("places", 1, 20, "Places"), ("price", PRICE_MIN, PRICE_MAX, "The price"), ("days", 1, 60, "Delivery days")):
        if key in changes:
            n = _whole(changes[key], low, high)
            if n is None:
                return C.fail("%s: a whole number from %d to %d." % (word, low, high))
            s[key] = n
    if "refund" in changes:
        s["refund"] = C.text(changes["refund"], 600, multiline=True)
    if "on" in changes:
        s["on"] = changes["on"] is True
        if s["on"] and missing(s):
            return C.fail("Before it can go on, it needs: %s." % ", ".join(missing(s)))
    if s["on"] and missing(s):
        s["on"] = False
    C.set_setting(SETTING, s)
    return C.ok(on=s["on"])


@anvil.server.callable(require_user=True)
@tables.in_transaction
def admin_deliver_review(review_id, text):
    C.require_admin()
    row = C.row_by_id(app_tables.case_reviews, review_id)
    if row is None or row["status"] not in ("paid", "delivered"):
        return C.fail("Only a paid review can be delivered.")
    words = C.text(text, 20000, multiline=True)
    if len(words) < 200:
        return C.fail("That is very short for something somebody paid for. Write at least a few paragraphs.")
    first = row["status"] == "paid"
    row.update(status="delivered", review=words, delivered=C.now() if first else row["delivered"], updated=C.now())
    return C.ok(item=_admin_row(row))


@anvil.server.callable(require_user=True)
def admin_refund_review(review_id):
    C.require_admin()
    row = C.row_by_id(app_tables.case_reviews, review_id)
    if row is None or row["status"] not in ("paid", "delivered") or not row["payment_intent"]:
        return C.fail("There is no payment to give back.")
    try:
        Lifetime._stripe("refunds", [("payment_intent", row["payment_intent"])])
    except Exception as e:
        print("Review refund failed: %r" % (e,))
        return C.fail("Stripe said no: %s" % (getattr(e, "content", None) or e,))
    row.update(status="refunded", updated=C.now())
    return C.ok(item=_admin_row(row))
