import json
import random

import anvil.server
from anvil import *
from anvil.js import window

from ._anvil_designer import PortfolioTemplate
from ... import lifetime, px, router, state
from ... import pfmodel as P

PARTS = ["index_part", "play_part", "end_part", "missing_part"]
STORE = "pf_run"        # a visitor's own run, in this browser only


class Portfolio(PortfolioTemplate):
    """#portfolio: the companies and the member's runs. #portfolio/try: a visitor's run, played and kept in this browser.
    #portfolio/<id>: a member's run, played by the server (Portfolio.play_quarter). Each quarter: move people, write the
    note, play. After the last one: the debrief. The rules are pfmodel.py on both sides."""

    def __init__(self, args=(), **properties):
        super().__init__(**properties)
        self.arg = args[0] if args else ""
        self.run: dict = {}     # a visitor's run {scn, truth, log}; empty for members
        self.v: dict = {}
        self.alloc: dict = {}
        self.debrief: dict = {}
        self.sel = None
        self.scene.pickable = True
        self.rules_panel.items = [list(r) for r in P.RULES]
        self.bets_panel.add_event_handler("x-people", self._people)
        self.companies_panel.add_event_handler("x-start", self._start)
        self.runs_panel.add_event_handler("x-delete", self._delete)
        state.set_control_attr(self.why_box, "maxlength", "1200")
        self.crumb.visible = bool(self.arg)
        self._show()
        if not self.arg:
            self._index()
        elif self.arg == "try":
            if state.me():
                router.replace("portfolio")
                self.crumb.visible = False
                self._index()
                return
            self.run = self._stored() or self._fresh()
            self._draw(P.view(self.run), P.debrief(self.run) if len(self.run["log"]) >= P.SCN[self.run["scn"]]["quarters"] else None, None)
        else:
            r = anvil.server.call("get_portfolio_run", self.arg) if state.me() else {"ok": False}
            if not r.get("ok"):
                self._show("missing_part")
                self.rules_box.visible = False
                px.set_text(self.dom_nodes["title"], "Run not found")
                return
            self._draw(r["view"], r.get("debrief"), r.get("points"))

    def _show(self, *names):
        for p in PARTS:
            getattr(self, p).visible = p in names

    # ---- a visitor's run
    def _fresh(self):
        scn = P.SCN["invoice"]
        run = {"scn": "invoice", "truth": {b["id"]: random.random() < b["chance"] for b in scn["bets"] if b["kind"] == "bet"}, "log": []}
        state.store_set(STORE, json.dumps(run))
        return run

    def _stored(self):
        raw = state.store_get(STORE)
        if not raw:
            return None
        try:
            run = json.loads(raw)
            P.view(run)
            return run
        except Exception as e:  # an old or damaged copy in this browser: say so in the console and begin a new run
            print("portfolio: the saved run could not be read, starting a new one (%r)" % (e,))
            return None

    # ---- index
    def _index(self):
        n = self.dom_nodes
        px.set_text(n["title"], "The Portfolio")
        px.set_text(n["lead"], "You have one team and too many good ideas. Move people between bets, quarter by quarter, and live with what you left short.")
        d = anvil.server.call("get_portfolio")
        guest = not d["signed_in"]
        local = self._stored()
        for s in d["scenarios"]:
            s["button"] = "Sign up to play" if guest and s["paid"] else "Go on" if guest and local and local["log"] else "Start"
        self.companies_panel.items = d["scenarios"]
        self.runs_panel.items = d["runs"]
        self.runs_box.visible = bool(d["runs"])
        self.keep_box.visible = bool(not guest and local and local["log"])
        mine = [r for r in d["runs"]]
        if mine:
            full = state.call("get_portfolio_run", mine[0]["id"])
            view = full["view"] if full else None
            px.set_text(n["scene_note"], "Your latest run: %s, quarter %d of %d." % (mine[0]["title"], mine[0]["q"], mine[0]["quarters"]))
        else:
            view = None
        if view is None:
            view = P.view(P.auto_run("invoice", {"selfserve": True, "assist": False, "market": True}, "rule", 4))
            px.set_text(n["scene_note"], "An example, not a real company: the invoicing company after four quarters of a careful plan.")
        self.index_scene.show_view(view)
        self._show("index_part")

    def _start(self, scn, locked, **event_args):
        if not state.me():
            if P.SCN[scn]["paid"]:
                router.remember_after("#portfolio")
                router.go("auth", "signup")
            else:
                router.go("portfolio", "try")
            return
        if locked and not lifetime.gate("This longer company", was_free=True):
            return
        r = state.call("start_portfolio", scn)
        if r:
            router.go("portfolio", r["id"])

    def _delete(self, run_id, **event_args):
        if confirm("The run and its notes are gone for good.", title="Delete this run?", buttons=[("Cancel", False), ("Delete", True)]) and state.call("delete_portfolio_run", run_id):
            self._index()

    @handle("keep_button", "click")
    def keep_button_click(self, **event_args):
        r = state.call("keep_portfolio", self._stored())
        if r:
            state.store_set(STORE, "")
            router.go("portfolio", r["id"])

    # ---- a quarter
    def _draw(self, v, debrief, points):
        self.v, self.debrief = v, debrief or {}
        n = self.dom_nodes
        px.title(v["title"])
        px.set_text(n["title"], v["title"])
        if v["done"]:
            return self._end(points)
        px.set_text(n["lead"], "Quarter %d of %d" % (v["q"], v["quarters"]))
        self.alloc = {x["id"]: x["people"] for x in v["bets"]}
        over = sum(self.alloc.values()) - v["people"]
        while over > 0:   # a cut: it comes off the biggest teams first, and the learner decides from there
            k = max(self.alloc, key=lambda i: self.alloc[i])
            self.alloc[k] -= 1
            over -= 1
        ev = v["event"]
        self.event_box.visible = bool(ev)
        if ev:
            px.set_text(n["event_from"], ev["from"])
            px.set_text(n["event_text"], ev["text"])
        first = v["q"] == 1
        self.brief_box.visible = first
        px.set_text(n["brief1"], v["brief"][0])
        px.set_text(n["brief2"], v["brief"][1])
        px.set_text(n["plan_head"], "The plan you inherited. Change it." if first else "Who works on what in quarter %d?" % v["q"])
        self.last_box.visible = not first
        if not first:
            last = v["history"][-1]
            px.set_text(n["last_head"], "Quarter %d: %s earned" % (last["q"], P.money(last["revenue"])))
            self.last_panel.items = last["notes"]
            px.set_text(n["last_why"], "You wrote: \u201c%s\u201d" % last["why"])
        top = min(v["people"], 26)
        self.bets_panel.items = [dict(x, max=max(top, self.alloc[x["id"]])) for x in v["bets"] if not (x.get("shipped") and not self.alloc[x["id"]])]
        self.why_box.text = ""
        self.play_button.text = "Play quarter %d" % v["q"]
        self.play_button.enabled = True
        px.set_text(n["play_note"], "The note is part of the exercise: you mark it yourself at the end." if state.me() else
                    "No account needed. This run stays in this browser and nothing is sent.")
        self._refresh()
        self._show("play_part")

    def _refresh(self):
        v, n = self.v, self.dom_nodes
        fc = P.forecast(v, self.alloc)
        free = v["people"] - sum(self.alloc.values())
        for item in self.bets_panel.items:
            form = item.get("_form")
            if form is not None:
                form.update(self.alloc[item["id"]], fc[item["id"]], free)
                form.select(item["id"] == self.sel)
        px.set_text(n["n_q"], "%d of %d" % (v["q"], v["quarters"]))
        px.set_text(n["n_rate"], P.money(v["rate"]))
        px.set_text(n["n_debt"], P.num(v["debt"]))
        px.set_text(n["n_free"], "%d of %d" % (free, v["people"]))
        n["n_free"].className = "hot" if free else ""
        self.scene.show_view(v, self.alloc, self.sel, fc)

    def _people(self, bet, n, **event_args):
        free = self.v["people"] - sum(self.alloc.values())
        self.alloc[bet] = max(0, min(int(n), self.alloc[bet] + free))
        self.sel = bet
        self._refresh()

    @handle("scene", "pick")
    def scene_pick(self, bet, **event_args):
        self.sel = bet
        for item in self.bets_panel.items:
            form = item.get("_form")
            if form is not None:
                form.select(item["id"] == bet, scroll=True)
        self.scene.show_view(self.v, self.alloc, bet, P.forecast(self.v, self.alloc))

    @handle("play_button", "click")
    def play_button_click(self, **event_args):
        why = (self.why_box.text or "").strip()
        if len(why) < P.WHY_MIN:
            state.toast("Write your note first: who gets less, and why?", "error")
            state.focus(self.why_box)
            return
        free = self.v["people"] - sum(self.alloc.values())
        if free and not confirm("%s nothing to do this quarter." % ("1 person has" if free == 1 else "%d people have" % free), title="Leave them free?",
                                buttons=[("Back", False), ("Play anyway", True)]):
            return
        self.play_button.enabled = False
        self.sel = None
        if self.run:
            alloc, problem = P.clean_alloc(P.SCN[self.run["scn"]], self.v["q"], self.alloc)
            if problem:
                state.toast(problem, "error")
                self.play_button.enabled = True
                return
            self.run["log"].append({"alloc": alloc, "why": why})
            state.store_set(STORE, json.dumps(self.run))
            v = P.view(self.run)
            self._draw(v, P.debrief(self.run) if v["done"] else None, None)
        else:
            r = state.call("play_quarter", self.arg, self.v["q"], self.alloc, why)
            if not r:
                self.play_button.enabled = True
                return
            self._draw(r["view"], r.get("debrief"), r.get("points"))
        window.scrollTo(0, 0)

    # ---- the debrief
    def _end(self, points):
        d, n = self.debrief, self.dom_nodes
        cmp = d["compare"]
        you = cmp[0]["value"]
        beaten = [c for c in cmp[1:] if you > c["value"] + 0.5]
        px.set_text(n["lead"], "The run is over. Here is what your choices did.")
        px.set_text(n["e_value"], P.money(you))
        px.set_text(n["e_verdict"], "Better than all three simple plans." if len(beaten) == 3 else
                    "Better than %d of the three simple plans." % len(beaten) if beaten else "None of the three simple plans did worse. Look below for why.")
        lo, hi = min(c["value"] for c in cmp), max(c["value"] for c in cmp)
        self.compare_panel.items = [{"name": c["name"], "text": P.money(c["value"]), "pct": 100.0 * (c["value"] - lo) / (hi - lo) if hi - lo > 1 else 50.0, "you": c["id"] == "you"} for c in cmp]
        s = d["starved"]
        top, idle = s[0], min(s, key=lambda x: x["less"])
        if top["more"] >= 1:
            px.set_text(n["e_starve"], "What you starved most: %s" % top["name"])
            sub = "Four more people there every quarter would have added %s." % P.money(top["more"])
        else:
            px.set_text(n["e_starve"], "Nothing was left short")
            sub = "Four more people would not have helped anywhere."
        if idle["spent"] and idle["id"] != top["id"]:
            sub += " The people you would have missed least were on: %s." % idle["name"]
        px.set_text(n["e_starve_sub"], sub)
        self.starve_panel.items = s
        facts = ["%s changed teams. Getting started cost %s person-quarters." % (state.plural(d["moved"], "person", "people"), P.num(d["lost_moving"])) if d["moved"] else "Nobody changed teams: the plan you inherited stayed as it was."]
        for x in d["after_no"]:
            facts.append("%s got %s person-quarters after its test had said no." % (x["name"], P.num(x["work"])))
        facts.append("Debt went from %s to %s." % (P.num(d["debt0"]), P.num(d["debt"])))
        facts.append("You finished %d of 3 tests. In this run %s. Which bets work is drawn again every time." % (
            d["tested"], "none of the bets would have worked" if not d["works"] else "the ones that would have worked: " + ", ".join(d["works"]).lower()))
        self.facts_panel.items = facts
        self.quarters_panel.items = self.v["history"]
        self.rubric.items = P.CRITERIA
        self.rate_button.visible = state.me() is not None
        self.rate_button.enabled = points is None
        self.rate_button.text = "Save my marks" if points is None else "Marks saved"
        if points is not None:
            self.rubric.set_value(points)
        self.signup_box.visible = not state.me()
        self.end_scene.show_view(self.v)
        self._show("end_part")

    @handle("rate_button", "click")
    def rate_button_click(self, **event_args):
        self.rate_button.enabled = False
        r = state.call("rate_portfolio", self.arg, self.rubric.value(), px.today())
        if not r:
            self.rate_button.enabled = True
            return
        self.rubric.lock()
        self.rate_button.text = "Marks saved"
        state.toast("Saved" + (" · +%d XP" % r["xp_gained"] if r["xp_gained"] else ""), "ok")

    @handle("again_button", "click")
    def again_button_click(self, **event_args):
        if self.run:
            self.run = self._fresh()
            self._draw(P.view(self.run), None, None)
            window.scrollTo(0, 0)
            return
        self._start(self.v["scn"], P.SCN[self.v["scn"]]["paid"] and not lifetime.unlocked(was_free=True))
