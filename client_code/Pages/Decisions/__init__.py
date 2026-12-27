import anvil.media
import anvil.server
from anvil import *
from anvil.js import window

from ._anvil_designer import DecisionsTemplate
from ... import lifetime, px, state

SURE = [("A coin toss: 50%", 50), ("Slightly: 60%", 60), ("Fairly: 70%", 70), ("Quite: 80%", 80), ("Very: 90%", 90), ("Almost certain: 95%", 95)]
WENT = [("As I expected", "as"), ("Better", "better"), ("Worse", "worse"), ("Too early to tell: ask me again in 60 days", "early")]
WENT_SHORT = {"as": "As expected", "better": "Better", "worse": "Worse"}
FIELDS = ("title", "choice", "why", "expected")


class Decisions(DecisionsTemplate):
    """#decisions: the member's real product decisions, private. What they expected is asked about again after 60 days, here and
    on Home (Decisions.py compares dates when they come; no emails). An entry can be corrected for a day."""

    def __init__(self, args=(), **properties):
        super().__init__(**properties)
        self.current: dict = {}
        self.d: dict = {}
        self.sure_box.items = SURE
        self.went_box.items = WENT
        self.again_box.items = [("Yes", True), ("No", False)]
        for b in (self.sure_box, self.went_box, self.again_box):
            b.include_placeholder, b.placeholder = True, "Pick one"
        for name, cap in (("title", 140), ("choice", 1500), ("why", 2000), ("expected", 1500), ("happened", 2500), ("learned", 1500)):
            state.set_control_attr(getattr(self, name + "_box"), "maxlength", str(cap))
        for p in (self.due_panel, self.open_panel, self.done_panel):
            p.add_event_handler("x-open", self._open)
        self._load()

    def _part(self, name):
        for p in ("list_part", "edit_part", "look_part"):
            getattr(self, p).visible = p == name
        window.scrollTo(0, 0)

    def _load(self):
        d = state.call("get_decisions", px.today())
        if d:
            self.d = d
        self._list()

    def _list(self):
        items = self.d.get("items", [])
        due = [x for x in items if x["due"]]
        waiting = [x for x in items if not x["closed"] and not x["due"]]
        done = [x for x in items if x["closed"]]
        self.due_box.visible, self.open_box.visible, self.done_box.visible = bool(due), bool(waiting), bool(done)
        self.due_panel.items = [{"id": x["id"], "title": x["title"], "sub": "You were %d%% sure on %s" % (x["sure"], px.date(x["decided"], "short")), "val": "Look back", "hot": True} for x in due]
        self.open_panel.items = [{"id": x["id"], "title": x["title"], "sub": "%d%% sure" % x["sure"], "val": "Asked again %s" % px.date(x["look_on"], "short")} for x in waiting]
        self.done_panel.items = [{"id": x["id"], "title": x["title"], "sub": "%d%% sure. %s." % (x["sure"], "Would decide the same" if x["again"] else "Would decide differently"), "val": WENT_SHORT.get(x["verdict"], ""), "hot": x["verdict"] == "worse"} for x in done]
        self.empty_note.visible = not items
        t = self.d.get("tally") or {"n": 0, "need": 3}
        n = self.dom_nodes
        self.tally_box.visible = bool(items)
        if t["need"]:
            px.set_text(n["tally_head"], "How sure, and how often right")
            px.set_text(n["tally"], "Shown after three finished ones: %d to go." % t["need"])
        else:
            px.set_text(n["tally_head"], "%d%% sure, %d%% as expected or better" % (t["sure"], t["pct"]))
            gap = t["sure"] - t["pct"]
            px.set_text(n["tally"], "From %d finished decisions: %d went as expected or better, and you would decide %d the same way again. %s" % (t["n"], t["good"], t["again"],
                        "You are surer than your results: ask what you are not seeing before the next one." if gap >= 15 else "You are more careful than your results: you could decide sooner." if gap <= -15 else "How sure you feel and how it goes are close.")
                        + (" With so few, take it as a hint." if t["n"] < 10 else ""))
        self._part("list_part")

    # ---- writing one down
    @handle("new_button", "click")
    def new_button_click(self, **event_args):
        if len(self.d.get("items", [])) >= self.d.get("free", 10) and not self.d.get("unlocked") and not lifetime.gate("More than %d decisions" % self.d["free"]):
            return
        self._edit(None)

    def _open(self, id, **event_args):
        x = next((i for i in self.d["items"] if i["id"] == id), None)
        if x is None:
            return
        if x["editable"] and not x["due"]:
            self._edit(x)
        else:
            self._look(x)

    def _edit(self, x):
        self.current = x or {}
        n = self.dom_nodes
        px.set_text(n["edit_head"], "Correct it" if x else "A decision")
        px.set_text(n["edit_note"], "You can correct it for a day. After that it stays as you wrote it, so that hindsight can\u2019t improve it.")
        for f in FIELDS:
            getattr(self, f + "_box").text = x[f] if x else ""
        self.sure_box.selected_value = x["sure"] if x else None
        n["decided"].value = x["decided"] if x else px.today()
        n["decided"].max = px.today()
        self.edit_delete_button.visible = x is not None
        self._part("edit_part")
        state.focus(self.title_box)

    @handle("save_button", "click")
    def save_button_click(self, **event_args):
        data = {f: getattr(self, f + "_box").text or "" for f in FIELDS}
        data["sure"], data["decided"] = self.sure_box.selected_value, str(self.dom_nodes["decided"].value or "")
        self.save_button.enabled = False
        r = anvil.server.call("save_decision", self.current["id"] if self.current else None, data, self.current["stamp"] if self.current else None, px.today())
        self.save_button.enabled = True
        if self._failed(r, self._edit):
            return
        state.toast("Written down. You are asked about it on %s." % px.date(r["decision"]["look_on"], "long"), "ok")
        self._load()

    def _failed(self, r, reopen):
        if r.get("ok"):
            return False
        if r.get("locked"):
            lifetime.gate("More than %d decisions" % self.d["free"])
            return True
        state.toast(r.get("error") or "That didn't work.", "error")
        if r.get("stale"):
            reopen(r["stale"])
        return True

    # ---- looking back
    def _look(self, x):
        self.current = x
        n = self.dom_nodes
        px.set_text(n["l_title"], x["title"])
        px.set_text(n["l_when"], "Decided on %s, %d%% sure" % (px.date(x["decided"], "long"), x["sure"]))
        px.set_text(n["l_choice"], x["choice"])
        px.set_text(n["l_why"], x["why"] or "You gave no reason then.")
        px.set_text(n["l_expected"], x["expected"])
        done = x["closed"]
        early = not done and not x["due"]
        self.look_form.visible, self.look_done.visible = not done and not early, done
        self.wait_box.visible = early
        px.set_text(n["l_wait"], "You are asked what happened on %s." % px.date(x["look_on"], "long"))
        self._answer_boxes(x)
        if done:
            px.set_text(n["d_head"], WENT_SHORT.get(x["verdict"], ""))
            px.set_text(n["d_happened"], x["happened"])
            px.set_text(n["d_again"], "Knowing only what you knew then, you would decide %s." % ("the same" if x["again"] else "differently"))
            px.set_text(n["d_learned"], x["learned"])
            n["d_learned_row"].hidden = not x["learned"]
        self._part("look_part")

    def _answer_boxes(self, x):
        self.happened_box.text, self.learned_box.text = x["happened"], x["learned"]
        self.went_box.selected_value = None
        self.again_box.selected_value = None
        self.again_field.visible = True

    @handle("sooner_button", "click")
    def sooner_button_click(self, **event_args):
        self.wait_box.visible, self.look_form.visible = False, True
        state.focus(self.happened_box)

    @handle("went_box", "change")
    def went_box_change(self, **event_args):
        self.again_field.visible = self.went_box.selected_value != "early"

    @handle("look_button", "click")
    def look_button_click(self, **event_args):
        self.look_button.enabled = False
        r = anvil.server.call("look_back", self.current["id"], self.happened_box.text or "", self.went_box.selected_value, self.again_box.selected_value, self.learned_box.text or "", self.current["stamp"], px.today())
        self.look_button.enabled = True
        if self._failed(r, self._look):
            return
        state.toast("Kept · +%d XP" % r["xp_gained"] if r["xp_gained"] else "Asked again on %s" % px.date(r["decision"]["look_on"], "long"), "ok")
        self._load()

    @handle("date_button", "click")
    def date_button_click(self, **event_args):
        x = self.current
        day = x["look_on"].replace("-", "")
        title = "Look back at a decision"   # no details: calendars are often shared
        lines = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//Product Expert//Decision journal//EN", "BEGIN:VEVENT", "UID:%s-%s@productexpert.yourupskill.com" % (day, "".join([c for c in x["id"] if c.isdigit()])),
                 "DTSTAMP:%sT090000Z" % px.today().replace("-", ""), "DTSTART;VALUE=DATE:" + day, "SUMMARY:" + title, "URL:%s/#decisions" % window.location.origin, "END:VEVENT", "END:VCALENDAR", ""]
        anvil.media.download(BlobMedia("text/calendar", "\r\n".join(lines).encode("utf-8"), name="look-back.ics"))

    @handle("back_button", "click")
    @handle("look_back_button", "click")
    def back_button_click(self, **event_args):
        if self.edit_part.visible and any((getattr(self, f + "_box").text or "").strip() != ((self.current or {}).get(f) or "") for f in FIELDS) and not confirm("What you wrote here isn't saved.", title="Leave without saving?", buttons=[("Stay", False), ("Leave", True)]):
            return
        self._list()

    @handle("edit_delete_button", "click")
    @handle("delete_button", "click")
    def delete_button_click(self, **event_args):
        if self.current and confirm("It is gone for good, also from the count.", title="Delete this decision?", buttons=[("Cancel", False), ("Delete", True)]) and state.call("delete_decision", self.current["id"]):
            self._load()
