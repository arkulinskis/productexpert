"""Second Reader (#second): a person the member chooses marks one written answer through a link, without an account.

What the link shows is a copy made when the link is created: the challenge's situation and question, the answer, the
criteria, and the member's typed name only if they ticked that. Never the model answer, the member's own marks, their
email or anything else they wrote. Switched off, the link shows nothing; deleting it deletes the marks too.
"""
import random

import anvil.server
from anvil.tables import app_tables
import anvil.tables as tables

from . import common as C
from . import Curriculum as K
from . import Learning as L
from . import Lifetime

FREE_OPEN = 1
MAX_OPEN = 20
MAX_MARKS = 8
CHARS = "abcdefghjkmnpqrstuvwxyz23456789"
_RNG = random.SystemRandom()
LOCKED = "You can have one open link at a time for free. Switch the other one off, or get lifetime access for more."
CLOSED = "This link is switched off or doesn't exist. Ask the person who sent it for a new one."


def _code():
    while True:
        c = "".join(_RNG.choice(CHARS) for _ in range(14))
        if app_tables.second_reads.get(code=c) is None:
            return c


def _marks(row):
    return sorted(app_tables.reader_marks.search(share=row), key=lambda r: r["created"])


def _mine(row):
    ch = K.CHALLENGES.get(row["challenge"])
    if ch is None:
        return None
    marks = [{"reader": m["reader"] or "A reader", "points": m["points"] or [], "strong": m["strong"] or "", "missing": m["missing"] or "",
              "created": C.iso(m["created"])} for m in _marks(row)]
    return {"code": row["code"], "challenge": ch["id"], "title": ch["title"], "module": ch.get("module"), "rubric": list(ch["rubric"]), "own": row["own"] or [],
            "answer": row["answer"], "active": bool(row["active"]), "named": bool(row["name"]), "created": C.iso(row["created"]), "marks": marks}


def _own(code, me):
    row = app_tables.second_reads.get(code=C.text(code, 40))
    return row if row is not None and row["user"] == me else None


def _open_count(me):
    return len(app_tables.second_reads.search(user=me, active=True))


def _may_open(me):
    n = _open_count(me)
    if n >= FREE_OPEN and not Lifetime.unlocked(me, was_free=True):
        return LOCKED
    return "You have %d open links. Switch some off first." % MAX_OPEN if n >= MAX_OPEN else None


@anvil.server.callable(require_user=True)
@tables.in_transaction
def start_second_read(attempt_id, show_name=False):
    """A link for one recorded attempt at a challenge."""
    me = C.require_user()
    a = C.row_by_id(app_tables.attempts, attempt_id)
    if a is None or a["user"] != me or a["challenge"] not in K.CHALLENGES:
        return C.fail("That answer isn't yours, or it was deleted.")
    problem = _may_open(me)
    if problem:
        return C.fail(problem)
    if C.rate_limited("second", 20, 3600):
        return C.fail("That's a lot of links in one hour. Take a break and come back.")
    name = (me["display_name"] or "").strip() if show_name else ""
    if show_name and not name:
        return C.fail("Add your name in your profile first, or leave it off the link.")
    row = app_tables.second_reads.add_row(user=me, code=_code(), challenge=a["challenge"], answer=a["answer"], own=list(a["points"] or []),
                                          name=name or None, active=True, created=C.now(), is_demo=False)
    return C.ok(item=_mine(row))


@anvil.server.callable(require_user=True)
def my_second_reads():
    me = C.require_user()
    rows = app_tables.second_reads.search(tables.order_by("created", ascending=False), user=me)
    return {"items": [x for x in (_mine(r) for r in rows) if x], "unlocked": Lifetime.unlocked(me, was_free=True), "free": FREE_OPEN}


@anvil.server.callable(require_user=True)
@tables.in_transaction
def set_second_read(code, active):
    me = C.require_user()
    row = _own(code, me)
    if row is None:
        return C.fail("That link isn't yours, or it was deleted.")
    if active and not row["active"]:
        problem = _may_open(me)
        if problem:
            return C.fail(problem)
    row["active"] = bool(active)
    return C.ok(item=_mine(row))


@anvil.server.callable(require_user=True)
def delete_second_read(code):
    me = C.require_user()
    row = _own(code, me)
    if row is None:
        return C.fail("That link isn't yours, or it was deleted.")
    for m in list(app_tables.reader_marks.search(share=row)):
        m.delete()
    row.delete()
    return C.ok()


@anvil.server.callable
def get_second_read(code):
    """Public: what the reader sees."""
    if C.rate_limited("second_look", 60, 600):
        return C.fail("Too many lookups. Please wait a few minutes.")
    row = app_tables.second_reads.get(code=C.text(code, 40))
    ch = K.CHALLENGES.get(row["challenge"]) if row is not None and row["active"] else None
    if row is None or ch is None:
        return C.fail(CLOSED)
    me = C.me()
    return C.ok(title=ch["title"], situation=ch["situation"], ask=ch["ask"], answer=row["answer"], rubric=list(ch["rubric"]), name=row["name"] or "",
                mine=me is not None and row["user"] == me, full=len(app_tables.reader_marks.search(share=row)) >= MAX_MARKS)


@anvil.server.callable
@tables.in_transaction
def mark_second_read(code, points, strong, missing, reader=None):
    """Public: the reader's marks. No account; the name is whatever they type, or none."""
    row = app_tables.second_reads.get(code=C.text(code, 40))
    ch = K.CHALLENGES.get(row["challenge"]) if row is not None and row["active"] else None
    if row is None or ch is None:
        return C.fail(CLOSED)
    me = C.me()
    if me is not None and row["user"] == me:
        return C.fail("This is your own answer. Send the link to someone else.")
    missing = C.text(missing, 1200, multiline=True)
    if len(missing) < 10:
        return C.fail("Write one thing that is missing or unclear. It is the part that helps most.")
    if C.rate_limited("second_mark", 10, 3600) or len(app_tables.reader_marks.search(share=row)) >= MAX_MARKS:
        return C.fail("This answer already has all the readers it can take. Thank you for offering.")
    clean, _pct = L.score_points(points, len(ch["rubric"]))
    app_tables.reader_marks.add_row(share=row, reader=C.text(reader, 60) or None, points=clean, strong=C.text(strong, 1200, multiline=True),
                                    missing=missing, created=C.now())
    return C.ok()


def new_marks(me):
    """For Home: marks from the last 14 days."""
    n = 0
    for row in app_tables.second_reads.search(user=me):
        n += len([m for m in _marks(row) if (C.now() - m["created"]).days < 14])
    return n
