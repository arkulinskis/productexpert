"""Hiring manager notes (#notes): short interviews with real people who hire product directors. Only the admin adds them, and
none can be published without the words in which the person gave permission, how they gave it and when. That proof stays
with the admin. The page is hidden until one is published. Nothing here is ever made up: with no interviews there is no page."""
import datetime as dt

import anvil.server
from anvil.tables import app_tables
import anvil.tables as tables

from . import common as C

MAX_NOTES = 200
QUESTIONS = [
    "What makes you stop reading an application for a director of product?",
    "Which question do you always ask, and what are you listening for?",
    "Tell me about an answer you still remember. What was good about it?",
    "What do strong senior product managers most often get wrong in that interview?",
    "How do you find out whether someone can stop things?",
    "What did the last person you hired as a director do in the first ninety days that told you that you were right, or wrong?",
]


def _row(r, admin=False):
    out = {"id": r.get_id(), "name": r["name"], "role": r["role"], "answers": [a for a in (r["answers"] or []) if a.get("a")], "month": C.iso(r["permission_on"])}
    if admin:
        out.update(answers=list(r["answers"] or []), permission_words=r["permission_words"] or "", permission_how=r["permission_how"] or "", permission_on=C.iso(r["permission_on"]), published=bool(r["published"]))
    return out


def any_published():
    return len(app_tables.manager_notes.search(published=True)) > 0


@anvil.server.callable
def get_manager_notes():
    return {"items": [_row(r) for r in app_tables.manager_notes.search(tables.order_by("created", ascending=False), published=True)]}


@anvil.server.callable(require_user=True)
def admin_manager_notes():
    C.require_admin()
    return {"items": [_row(r, admin=True) for r in app_tables.manager_notes.search(tables.order_by("created", ascending=False))], "questions": QUESTIONS}


@anvil.server.callable(require_user=True)
@tables.in_transaction
def admin_save_manager_note(note_id, data):
    C.require_admin()
    if not isinstance(data, dict):
        return C.fail("That note can't be saved.")
    given = data.get("answers") if isinstance(data.get("answers"), list) else []
    answers = [{"q": q, "a": C.text(given[i] if i < len(given) else "", 3000, multiline=True)} for i, q in enumerate(QUESTIONS)]
    vals: dict = {"name": C.text(data.get("name"), 100), "role": C.text(data.get("role"), 160), "answers": answers, "permission_words": C.text(data.get("permission_words"), 2000, multiline=True),
                  "permission_how": C.text(data.get("permission_how"), 300), "permission_on": None, "published": bool(data.get("published"))}
    raw = str(data.get("permission_on") or "")[:10]
    if raw:
        try:
            vals["permission_on"] = dt.date.fromisoformat(raw)
        except ValueError:
            return C.fail("The day of the permission isn't a date.")
        if vals["permission_on"] > C.now().date() + dt.timedelta(days=1):
            return C.fail("The permission can't be from the future.")
    if len(vals["name"]) < 2:
        return C.fail("Whose answers are these?")
    if vals["published"]:
        missing = [w for w, bad in (("their role", len(vals["role"]) < 3), ("at least one answer", not any(a["a"] for a in answers)), ("the words they gave permission in", len(vals["permission_words"]) < 15),
                                    ("how they gave it (an email, a signed form)", len(vals["permission_how"]) < 4), ("the day they gave it", vals["permission_on"] is None)) if bad]
        if missing:
            return C.fail("It can't be shown yet. Missing: %s." % ", ".join(missing))
    if note_id:
        row = C.row_by_id(app_tables.manager_notes, note_id)
        if row is None:
            return C.fail("That note was deleted.")
        row.update(updated=C.now(), **vals)
    else:
        if len(app_tables.manager_notes.search()) >= MAX_NOTES:
            return C.fail("There are %d notes already." % MAX_NOTES)
        row = app_tables.manager_notes.add_row(created=C.now(), updated=C.now(), **vals)
    return C.ok(note=_row(row, admin=True))


@anvil.server.callable(require_user=True)
def admin_delete_manager_note(note_id):
    C.require_admin()
    row = C.row_by_id(app_tables.manager_notes, note_id)
    if row is not None:
        row.delete()
    return C.ok()
