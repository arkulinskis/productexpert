"""The Portfolio (#portfolio): a member's runs. The rules live in client_code/pfmodel.py (one package in Anvil, so the
browser and the server play by the same numbers); here a run is stored, a quarter is played and paid companies are checked.

A run row keeps {scn, truth, log}. `truth` (which bets would work) is drawn here and never sent to the browser before
the test that finds it out, or before the run is over. Every quarter needs a written note first: that is the method.
"""
import random

import anvil.server
from anvil.tables import app_tables
import anvil.tables as tables

from . import common as C
from . import Learning as L
from . import Lifetime
from . import pfmodel as P

XP_RUN = 25
MAX_RUNS = 40
LOCKED = "This company is part of lifetime access. The invoicing company stays free, as often as you like."


def draw_truth(scn, rng=random):
    return {p["id"]: rng.random() < p["chance"] for p in scn["bets"] if p["kind"] == "bet"}


def _own(run_id, me):
    row = C.row_by_id(app_tables.portfolio_runs, run_id)
    return row if row is not None and row["user"] == me else None


def _brief(row):
    s = P.SCN[row["scn"]]
    return {"id": row.get_id(), "scn": s["id"], "title": s["title"], "q": min(int(row["quarter"] or 1), s["quarters"]), "quarters": s["quarters"],
            "done": bool(row["done"]), "value": row["value"], "beaten": row["score"], "updated": C.iso(row["updated"])}


def _full(row):
    run = row["run"]
    out = {"id": row.get_id(), "view": P.view(run), "points": row["points"], "done": bool(row["done"])}
    if out["view"]["done"]:
        out["debrief"] = P.debrief(run)
    return out


def latest(me):
    """The member's newest run for Home (its landscape), or None."""
    for row in app_tables.portfolio_runs.search(tables.order_by("updated", ascending=False), user=me):
        if row["scn"] in P.SCN:
            return dict(_brief(row), view=P.view(row["run"]))
    return None


def scenarios(me):
    out = []
    for s in P.SCENARIOS:
        out.append({"id": s["id"], "title": s["title"], "blurb": s["blurb"], "quarters": s["quarters"], "people": s["people"], "paid": s["paid"],
                    "locked": bool(s["paid"] and not Lifetime.unlocked(me, was_free=True))})
    return out


@anvil.server.callable
def get_portfolio():
    """The companies, and the member's own runs (newest first)."""
    me = C.me()
    rows = [] if me is None else [r for r in app_tables.portfolio_runs.search(tables.order_by("updated", ascending=False), user=me) if r["scn"] in P.SCN]
    return {"scenarios": scenarios(me), "runs": [_brief(r) for r in rows], "signed_in": me is not None}


def _add(me, run):
    done = len(run["log"]) >= P.SCN[run["scn"]]["quarters"]
    row = app_tables.portfolio_runs.add_row(user=me, scn=run["scn"], run=run, quarter=len(run["log"]) + 1, done=done, value=None, score=None,
                                            points=None, created=C.now(), updated=C.now(), is_demo=False)
    if done:
        _close(row)
    return row


def _close(row):
    d = P.debrief(row["run"])
    row.update(done=True, value=d["value"], score=d["score"])


@anvil.server.callable(require_user=True)
def start_portfolio(scn_id):
    me = C.require_user()
    s = P.SCN.get(scn_id)
    if s is None:
        return C.fail("That company doesn't exist.")
    if s["paid"] and not Lifetime.unlocked(me, was_free=True):
        return C.fail(LOCKED)
    if len(app_tables.portfolio_runs.search(user=me)) >= MAX_RUNS:
        return C.fail("You have %d runs. Delete a few first." % MAX_RUNS)
    if C.rate_limited("portfolio", 30, 3600):
        return C.fail("That's a lot of new runs in one hour. Take a break and come back.")
    row = _add(me, {"scn": scn_id, "truth": draw_truth(s), "log": []})
    return C.ok(id=row.get_id())


@anvil.server.callable(require_user=True)
def keep_portfolio(run):
    """Save the run a visitor started in this browser before signing in. Only the free company can be played that way."""
    me = C.require_user()
    if not isinstance(run, dict) or run.get("scn") not in P.SCN or P.SCN[run["scn"]]["paid"]:
        return C.fail("That run can't be saved.")
    s = P.SCN[run["scn"]]
    truth = run.get("truth") if isinstance(run.get("truth"), dict) else {}
    log = run.get("log") if isinstance(run.get("log"), list) else []
    clean = {"scn": s["id"], "truth": {p["id"]: bool(truth.get(p["id"])) for p in s["bets"] if p["kind"] == "bet"}, "log": []}
    for i, entry in enumerate(log[:s["quarters"]]):
        alloc, problem = P.clean_alloc(s, i + 1, entry.get("alloc") if isinstance(entry, dict) else None)
        if problem:
            return C.fail(problem)
        clean["log"].append({"alloc": alloc, "why": C.text(entry.get("why"), 1200, multiline=True)})
    if len(app_tables.portfolio_runs.search(user=me)) >= MAX_RUNS or C.rate_limited("portfolio", 30, 3600):
        return C.fail("You have a lot of runs already. Delete a few first.")
    return C.ok(id=_add(me, clean).get_id())


@anvil.server.callable(require_user=True)
def get_portfolio_run(run_id):
    me = C.require_user()
    row = _own(run_id, me)
    if row is None:
        return C.fail("That run isn't yours, or it was deleted.")
    return C.ok(**_full(row))


@anvil.server.callable(require_user=True)
@tables.in_transaction
def play_quarter(run_id, q, alloc, why):
    """Play quarter q with this plan. The note comes first; a quarter that was already played (another tab) is refused."""
    me = C.require_user()
    row = _own(run_id, me)
    if row is None:
        return C.fail("That run isn't yours, or it was deleted.")
    run = row["run"]
    s = P.SCN[run["scn"]]
    now_q = len(run["log"]) + 1
    if now_q > s["quarters"]:
        return C.fail("This run is over.")
    if q != now_q:
        return C.fail("That quarter was already played, perhaps in another tab. Reload the page to go on.")
    why = C.text(why, 1200, multiline=True)
    if len(why) < P.WHY_MIN:
        return C.fail("Write your note first: what gets less, and why (at least %d characters)." % P.WHY_MIN)
    alloc, problem = P.clean_alloc(s, q, alloc)
    if problem:
        return C.fail(problem)
    run = dict(run, log=list(run["log"]) + [{"alloc": alloc, "why": why}])
    row.update(run=run, quarter=now_q + 1, updated=C.now())
    if now_q == s["quarters"]:
        _close(row)
    return C.ok(**_full(row))


@anvil.server.callable(require_user=True)
@tables.in_transaction
def rate_portfolio(run_id, points, client_day=None):
    """After the debrief: the member's own ticks on their notes. The first rated run of each company gives XP."""
    me = C.require_user()
    row = _own(run_id, me)
    if row is None:
        return C.fail("That run isn't yours, or it was deleted.")
    if not row["done"]:
        return C.fail("Finish the run first.")
    clean, _pct = L.score_points(points, len(P.CRITERIA))
    first_time = row["points"] is None
    earlier = [r for r in app_tables.portfolio_runs.search(user=me, scn=row["scn"]) if r["points"] is not None]
    row.update(points=clean, updated=C.now())
    gained = 0
    if first_time:
        gained = 5 if earlier else XP_RUN
        L.add_xp(me, gained, L.today(client_day))
    return C.ok(points=clean, xp_gained=gained)


@anvil.server.callable(require_user=True)
def delete_portfolio_run(run_id):
    me = C.require_user()
    row = _own(run_id, me)
    if row is None:
        return C.fail("That run isn't yours, or it was deleted.")
    row.delete()
    return C.ok()
