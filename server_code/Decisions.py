"""The decision journal (#decisions): real product decisions, private to the member. What they expected is asked about again
60 days after they wrote it, on the page and on Home: no emails and no background job, the date is compared when they come.

    An entry can be corrected for a day. After that the first part stays as written, so hindsight can't improve it.
    A look back: as expected, better, worse, or too early to tell (asked again 60 days later).
"""
import datetime as dt

import anvil.server
from anvil.tables import app_tables
import anvil.tables as tables

from . import common as C
from . import Learning as L
from . import Lifetime

LOOK_DAYS = 60
FREE_DECISIONS = 10
MAX_DECISIONS = 300
EDIT_HOURS = 24
SURE = (50, 60, 70, 80, 90, 95)
LIMITS = {"title": 140, "choice": 1500, "why": 2000, "expected": 1500}
VERDICTS = ("as", "better", "worse", "early")
XP_LOOK = 5
LOCKED = "Your journal holds %d decisions for free. Lifetime access holds as many as you make; the ones you have stay yours, and you can always look back at them." % FREE_DECISIONS
STALE = "This decision was changed somewhere else since you opened it. Here is the newest version: nothing was overwritten."


def _aware(v):
    return v if v is None or v.tzinfo else v.replace(tzinfo=dt.timezone.utc)


def _public(r, day):
    out = {"id": r.get_id(), "sure": int(r["sure"] or 0), "decided": C.iso(r["decided"]), "look_on": C.iso(r["look_on"]), "closed": bool(r["closed"]), "happened": r["happened"] or "", "verdict": r["verdict"] or "",
           "again": r["again"], "learned": r["learned"] or "", "looked": C.iso(r["looked"]), "created": C.iso(r["created"]), "stamp": C.iso(r["updated"]),
           "due": not r["closed"] and r["look_on"] is not None and r["look_on"] <= day, "editable": not r["closed"] and not r["looked"] and _editable(r)}
    for k in LIMITS:
        out[k] = r[k] or ""
    return out


def _editable(r):
    return r["created"] is not None and C.now() - _aware(r["created"]) < dt.timedelta(hours=EDIT_HOURS)


def _own(decision_id, me):
    r = C.row_by_id(app_tables.decisions, decision_id)
    return r if r is not None and r["user"] == me else None


def tally(rows):
    """How sure the member was, on average, against how often it went as expected or better. None before three finished ones."""
    done = [r for r in rows if r["closed"] and r["verdict"] in ("as", "better", "worse")]
    if len(done) < 3:
        return {"n": len(done), "need": 3 - len(done)}
    good = len([r for r in done if r["verdict"] != "worse"])
    return {"n": len(done), "need": 0, "sure": int(round(sum(int(r["sure"] or 0) for r in done) / float(len(done)))), "good": good, "pct": int(round(100.0 * good / len(done))),
            "again": len([r for r in done if r["again"]])}


@anvil.server.callable(require_user=True)
def get_decisions(client_day=None):
    me = C.require_user()
    day = L.today(client_day)
    rows = list(app_tables.decisions.search(tables.order_by("created", ascending=False), user=me))
    return {"items": [_public(r, day) for r in rows], "tally": tally(rows), "free": FREE_DECISIONS, "unlocked": Lifetime.unlocked(me), "days": LOOK_DAYS}


def due_brief(me, day):
    """For Home: how many decisions are waiting to be looked at, and one title. None when nothing is due."""
    rows = [r for r in app_tables.decisions.search(user=me, closed=False) if r["look_on"] is not None and r["look_on"] <= day]
    if not rows:
        return None
    first = min(rows, key=lambda r: r["look_on"])
    return {"n": len(rows), "title": first["title"]}


@anvil.server.callable(require_user=True)
@tables.in_transaction
def save_decision(decision_id, data, stamp=None, client_day=None):
    me = C.require_user()
    if not isinstance(data, dict):
        return C.fail("That decision can't be saved.")
    day = L.today(client_day)
    vals: dict = {k: C.text(data.get(k), n, multiline=k != "title") for k, n in LIMITS.items()}
    if len(vals["title"]) < 3 or len(vals["choice"]) < 10:
        return C.fail("Give it a title, and say what you decided.")
    if len(vals["expected"]) < 10:
        return C.fail("What do you expect to happen? In 60 days that is the only part you can't write any more.")
    if isinstance(data.get("sure"), bool) or data.get("sure") not in SURE:
        return C.fail("How sure are you? Pick one.")
    vals["sure"] = int(data["sure"])
    try:
        decided = dt.date.fromisoformat(str(data.get("decided"))[:10])
    except ValueError:
        return C.fail("Which day did you decide?")
    if decided > day or decided < day - dt.timedelta(days=366):
        return C.fail("The day of the decision has to be within the last year, and not in the future.")
    vals["decided"] = decided
    if decision_id:
        row = _own(decision_id, me)
        if row is None:
            return C.fail("That decision isn't yours, or it was deleted.")
        if stamp != C.iso(row["updated"]):
            return dict(C.fail(STALE), stale=_public(row, day))
        if row["closed"] or row["looked"] or not _editable(row):
            return C.fail("It is more than a day old, so it stays as you wrote it. That is the point: hindsight can't improve it.")
        row.update(updated=max(C.now(), row["updated"] + dt.timedelta(milliseconds=1)), **vals)   # always a new stamp, also within one clock tick
        return C.ok(decision=_public(row, day))
    if C.rate_limited("decision", 40, 3600):
        return C.fail("That's a lot of decisions in one hour. Come back later.")
    have = len(app_tables.decisions.search(user=me))
    if have >= FREE_DECISIONS and not Lifetime.unlocked(me):
        return dict(C.fail(LOCKED), locked=True)
    if have >= MAX_DECISIONS:
        return C.fail("You have %d decisions. Delete a few first." % MAX_DECISIONS)
    row = app_tables.decisions.add_row(user=me, look_on=day + dt.timedelta(days=LOOK_DAYS), closed=False, happened="", verdict="", again=None, learned="", looked=None, created=C.now(), updated=C.now(), is_demo=False, **vals)
    return C.ok(decision=_public(row, day))


@anvil.server.callable(require_user=True)
@tables.in_transaction
def look_back(decision_id, happened, verdict, again, learned, stamp=None, client_day=None):
    me = C.require_user()
    day = L.today(client_day)
    row = _own(decision_id, me)
    if row is None:
        return C.fail("That decision isn't yours, or it was deleted.")
    if stamp != C.iso(row["updated"]):
        return dict(C.fail(STALE), stale=_public(row, day))
    if row["closed"]:
        return C.fail("You have looked back at this one already.")
    if verdict not in VERDICTS:
        return C.fail("Did it go as you expected? Pick one.")
    text = C.text(happened, 2500, multiline=True)
    if len(text) < 10:
        return C.fail("Write in a sentence what happened.")
    if verdict != "early" and not isinstance(again, bool):
        return C.fail("Knowing only what you knew then, would you decide the same? Pick one.")
    early = verdict == "early"
    row.update(happened=text, verdict=verdict, again=None if early else again, learned=C.text(learned, 1500, multiline=True), looked=C.now(), updated=C.now(), closed=not early)
    if early:
        row["look_on"] = day + dt.timedelta(days=LOOK_DAYS)
    else:
        L.add_xp(me, XP_LOOK, day)
    return C.ok(decision=_public(row, day), xp_gained=0 if early else XP_LOOK)


@anvil.server.callable(require_user=True)
def delete_decision(decision_id):
    row = _own(decision_id, C.require_user())
    if row is None:
        return C.fail("That decision isn't yours, or it was deleted.")
    row.delete()
    return C.ok()
