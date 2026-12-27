"""Hard conversations (#talk/<id>): practised in the browser by the rules in client_code/talkkit.py. A guest plays and
nothing is sent. A member can keep a talk and the message they wrote after it: private to them. The server plays the lines
again, so a saved ending is the one those lines lead to."""
import anvil.server
from anvil.tables import app_tables
import anvil.tables as tables

from . import common as C
from . import Learning as L
from . import talkkit as T

XP_FIRST, XP_AGAIN = 10, 2
MAX_RUNS = 100
MAX_MESSAGE = 3000


def _row(r, full=False):
    talk: dict = T.TALK.get(r["scn"]) or {}
    out = {"id": r.get_id(), "talk": r["scn"], "title": talk.get("title", "A talk we no longer have"), "ending": r["ending"] or "", "created": C.iso(r["created"])}
    if full:
        out.update(path=list(r["path"] or []), message=r["message"] or "")
    return out


@anvil.server.callable(require_user=True)
def get_talks():
    me = C.require_user()
    return {"items": [_row(r) for r in app_tables.talk_runs.search(tables.order_by("created", ascending=False), user=me)]}


@anvil.server.callable(require_user=True)
def get_talk(run_id):
    me = C.require_user()
    r = C.row_by_id(app_tables.talk_runs, run_id)
    return C.ok(run=_row(r, full=True)) if r is not None and r["user"] == me else C.fail("That talk isn't yours, or it was deleted.")


@anvil.server.callable(require_user=True)
@tables.in_transaction
def save_talk(talk, path, message, client_day=None):
    me = C.require_user()
    if not isinstance(talk, str) or talk not in T.TALK or not isinstance(path, (list, tuple)) or len(path) > 20 or not all(isinstance(p, str) and len(p) < 20 for p in path):
        return C.fail("That talk can't be saved.")
    played = T.play(talk, path)
    if not played.get("ok") or not played.get("done"):
        return C.fail("Finish the conversation first.")
    if C.rate_limited("talk_save", 30, 3600):
        return C.fail("That's a lot of talks in one hour. Take a break and come back.")
    runs = list(app_tables.talk_runs.search(user=me))
    if len(runs) >= MAX_RUNS:
        return C.fail("You have %d saved talks. Delete a few first." % MAX_RUNS)
    first = not [r for r in runs if r["scn"] == talk]
    row = app_tables.talk_runs.add_row(user=me, scn=talk, path=[str(p) for p in path], message=C.text(message, MAX_MESSAGE, multiline=True), ending=played["ending"]["head"], created=C.now(), is_demo=False)
    gained = XP_FIRST if first else XP_AGAIN
    L.add_xp(me, gained, L.today(client_day))
    return C.ok(run=_row(row), xp_gained=gained)


@anvil.server.callable(require_user=True)
def delete_talk(run_id):
    me = C.require_user()
    r = C.row_by_id(app_tables.talk_runs, run_id)
    if r is None or r["user"] != me:
        return C.fail("That talk isn't yours, or it was deleted.")
    r.delete()
    return C.ok()
