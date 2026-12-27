from anvil import *
from anvil.js import window

from ._anvil_designer import BudgetTemplate
from ... import budgetkit as B
from ... import px, state, wordcheck


class Budget(BudgetTemplate):
    """#budget: cut $1.8m a year from a made-up product line, see what follows by the stated rules, then write what the team
    reads. It all runs in the browser (budgetkit.py); members can keep a plan with its message (save_budget)."""

    def __init__(self, args=(), **properties):
        super().__init__(**properties)
        saved = state.store_get("budget_plan")
        plan, bad = B.clean(px_py(saved)) if saved else (None, "none")
        self.plan: dict = B.start() if bad or not plan else plan
        self.teams_panel.items = [{"id": t["id"], "kind": "team", "name": t["name"], "line": t["line"], "end": t["end"]} for t in B.TEAMS]
        self.spend_panel.items = [{"id": s["id"], "kind": "spend", "name": s["name"], "line": s["line"], "end": False} for s in B.SPEND]
        for p in (self.teams_panel, self.spend_panel):
            p.add_event_handler("x-step", self._step)
            p.add_event_handler("x-end", self._end)
        self.rules_panel.items = [list(r) for r in B.RULES]
        px.set_text(self.dom_nodes["care"], B.CARE)
        px.set_text(self.dom_nodes["question"], B.QUESTION)
        self.runs_panel.add_event_handler("x-open", self._open_run)
        state.set_control_attr(self.message_box, "maxlength", "4000")
        self.message_box.text = state.store_get("budget_text", "") or ""
        self.compare_box.visible = False
        self._runs()
        self._draw()

    def _runs(self):
        self.runs = []
        if state.me():
            d = state.call("get_budget_runs")
            self.runs = d["items"] if d else []
        self.runs_box.visible = bool(self.runs)
        self.runs_panel.items = [{"id": r["id"], "title": "%s found, %s" % (B.money(r["saved"]), state.plural(r["jobs"], "job") + " lost"), "sub": px.date(r["created"], "long")} for r in self.runs]

    def _copy(self):
        p = self.plan
        return {"people": dict(p["people"]), "cut": dict(p["cut"]), "end": list(p["end"])}

    def _try(self, new):
        plan, bad = B.clean(new)
        if bad:
            state.toast(bad, "error")
        else:
            self.plan = plan or B.start()
            state.store_set("budget_plan", px.js(plan))
        self._draw()

    def _step(self, kind, id, up, **event_args):
        new = self._copy()
        if kind == "team":
            new["people"][id] += 1 if up else -1
        else:
            new["cut"][id] += B.LINE[id]["step"] if up else -B.LINE[id]["step"]
        self._try(new)

    def _end(self, id, on, **event_args):
        new = self._copy()
        if on:
            new["end"].append(id)
            new["people"][id] = 0
        else:
            new["end"].remove(id)
            new["people"][id] = B.TEAM[id]["run"]
            over = sum(new["people"].values()) - B.PEOPLE
            if over > 0:
                new["people"][id] = max(1, new["people"][id] - over)
        self._try(new)

    def _draw(self):
        p = self.plan
        r = B.result(p)
        n = self.dom_nodes
        rows = {x["id"]: x for x in r["rows"]}
        free = B.PEOPLE - sum(p["people"].values())
        for form in self.teams_panel.get_components():
            x = rows[getattr(form, "item")["id"]]
            t = B.TEAM[x["id"]]
            if x["ended"]:
                text = "Ended. %s a year goes with it." % B.money(t["rev"])
            elif x["short"]:
                text = "%d short of the %d it needs to keep running." % (x["short"], x["need"])
            else:
                text = "%d keep it running%s" % (x["need"], ", %d for new work." % (x["now"] - x["need"]) if t["rev"] else ".")
            getattr(form, "show")(str(x["now"]), text, bool(x["short"]), x["ended"], x["now"] > 1 and not x["ended"], free > 0 and x["now"] < t["people"] + B.MAX_MOVE and not x["ended"])
        for form in self.spend_panel.get_components():
            s = B.LINE[getattr(form, "item")["id"]]
            c = p["cut"][s["id"]]
            getattr(form, "show")(B.money(c), "of %s a year" % B.money(s["max"]), c > s["slack"], False, c > 0, c < s["max"])
        done = r["left"] <= 0
        px.set_text(n["found"], B.money(r["saving"]))
        px.set_text(n["left"], "Found, of %s" % B.money(B.TARGET) if done else "%s to go" % B.money(r["left"]))
        n["left_box"].className = "" if done else "todo"
        px.set_text(n["jobs"], r["jobs"])
        px.set_text(n["risk"], B.money(r["risk"] + r["lost"]))
        px.set_text(n["new"], "%g" % r["new"])
        px.set_text(n["new_label"], "people\u2019s new work, was %g" % r["new_before"])
        self.says_panel.items = B.says(r)
        self.write_part.visible = done
        self.not_yet.visible = not done
        self._check()
        if self.compare_box.visible:
            self._compare(r)

    # ---- telling the team
    @handle("message_box", "change")
    def message_box_change(self, **event_args):
        state.store_set("budget_text", self.message_box.text or "")
        self._check()

    def _check(self):
        text = (self.message_box.text or "").strip()
        self.checks_panel.items = wordcheck.checks(text, B.MESSAGE_RULES) if len(text) >= 20 else []
        self.compare_button.enabled = len(text) >= 80
        px.set_text(self.dom_nodes["check_note"], "These count words, numbers and dates. They can't tell whether it is true or kind." if len(text) >= 20 else "Write it first. Then compare your plan and your words with others.")
        self.save_button.visible = bool(state.me())
        self.guest_line.visible = not state.me()

    @handle("compare_button", "click")
    def compare_button_click(self, **event_args):
        self.compare_box.visible = True
        self._compare(B.result(self.plan))
        self.dom_nodes["cmp_head"].scrollIntoView(px.js({"block": "start", "behavior": "auto"}))
        self.dom_nodes["cmp_head"].focus()

    def _cells(self, r):
        return [["Saved a year", B.money(r["saving"])], ["People who lose their job", str(r["jobs"])], ["Revenue lost or at risk", B.money(r["lost"] + r["risk"])], ["People\u2019s new work left", "%g" % r["new"]]]

    def _compare(self, r):
        rows = [{"name": "Yours", "line": "The plan you made on this page.", "cells": self._cells(r), "you": True}]
        for p in B.PLANS:
            rows.append({"name": p["name"], "line": p["line"], "cells": self._cells(B.result(B.clean(p["plan"])[0]))})
        self.compare_panel.items = rows
        px.set_text(self.dom_nodes["model"], B.MODEL)

    @handle("save_button", "click")
    def save_button_click(self, **event_args):
        self.save_button.enabled = False
        r = state.call("save_budget", self.plan, self.message_box.text or "", px.today())
        self.save_button.enabled = True
        if r:
            state.toast("Kept, only for you · +%d XP" % r["xp_gained"], "ok")
            self._runs()

    @handle("reset_button", "click")
    def reset_button_click(self, **event_args):
        self._try(B.start())

    def _open_run(self, id, **event_args):
        r = next((x for x in self.runs if x["id"] == id), None)
        if not r or not r["plan"]:
            return
        c = confirm("Your plan and message on this page are replaced by the ones from %s." % px.date(r["created"], "long"), title="Open this plan?", buttons=[("Delete it", "delete"), ("Cancel", None), ("Open", "open")])
        if c == "delete":
            if state.call("delete_budget_run", id):
                self._runs()
        elif c == "open":
            self.message_box.text = r["message"]
            state.store_set("budget_text", r["message"])
            self._try(r["plan"])
            window.scrollTo(0, 0)


def px_py(saved):
    """A plan from the browser's store as plain Python (a broken one becomes the starting plan)."""
    try:
        return {"people": {t["id"]: int(saved["people"][t["id"]]) for t in B.TEAMS}, "cut": {s["id"]: int(saved["cut"][s["id"]]) for s in B.SPEND}, "end": [str(x) for x in saved["end"]]}
    except Exception:
        return None
