"""The budget and headcount lab (#budget): cut $1.8m a year from a made-up product line, then tell the team in writing. The
sums live in client_code/budgetkit.py and run in the browser; a member's plan is worked out again here before it is kept."""
import anvil.server
from anvil.tables import app_tables
import anvil.tables as tables

from . import common as C
from . import Labs
from . import Learning as L
from . import budgetkit as B

MAX_RUNS = 60
MAX_MESSAGE = 4000


def _row(r):
    plan, bad = B.clean(r["plan"])
    res: dict = B.result(plan) if not bad else {}
    return {"id": r.get_id(), "plan": plan, "message": r["message"] or "", "saved": int(r["saved"] or 0), "jobs": res.get("jobs", 0), "created": C.iso(r["created"])}


@anvil.server.callable(require_user=True)
def get_budget_runs():
    me = C.require_user()
    return {"items": [_row(r) for r in app_tables.budget_runs.search(tables.order_by("created", ascending=False), user=me)]}


@anvil.server.callable(require_user=True)
@tables.in_transaction
def save_budget(plan, message, client_day=None):
    me = C.require_user()
    clean, bad = B.clean(plan)
    if bad:
        return C.fail(bad)
    res = B.result(clean)
    if res["left"] > 0:
        return C.fail("%s is still missing. Find it first, then save." % B.money(res["left"]))
    text = C.text(message, MAX_MESSAGE, multiline=True)
    if len(text) < 80:
        return C.fail("Write what the team reads, too. A plan nobody can explain isn't finished.")
    if C.rate_limited("budget_save", 30, 3600):
        return C.fail("That's a lot of plans in one hour. Take a break and come back.")
    if len(app_tables.budget_runs.search(user=me)) >= MAX_RUNS:
        return C.fail("You have %d saved plans. Delete a few first." % MAX_RUNS)
    row = app_tables.budget_runs.add_row(user=me, plan=clean, message=text, saved=res["saving"], created=C.now(), is_demo=False)
    first = len(app_tables.lab_runs.search(user=me, lab="budget")) == 0
    app_tables.lab_runs.add_row(user=me, lab="budget", score=100, detail={"saving": res["saving"], "jobs": res["jobs"]}, created=C.now(), is_demo=False)
    gained = Labs.LAB_XP if first else 2
    L.add_xp(me, gained, L.today(client_day))
    return C.ok(run=_row(row), first=first, xp_gained=gained)


@anvil.server.callable(require_user=True)
def delete_budget_run(run_id):
    me = C.require_user()
    r = C.row_by_id(app_tables.budget_runs, run_id)
    if r is None or r["user"] != me:
        return C.fail("That plan isn't yours, or it was deleted.")
    r.delete()
    return C.ok()
