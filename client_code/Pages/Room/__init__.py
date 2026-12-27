import anvil.server
from anvil import *
from anvil.js import window

from ._anvil_designer import RoomTemplate
from ... import px, router, state, talkkit

SOFT = 150      # seconds: a good answer is about two and a half minutes
IN_A_ROW = 3


class Room(RoomTemplate):
    """#room: the Interview room. Questions on strategy, people and conflict, three at a time, against a soft clock; what the
    panel listens for comes only after an answer (reveal_room). A member keeps answers, sees the weakest area and which
    question types no story covers. The hard conversations (#talk/<id>) are listed here too. #room/<area> starts at once."""

    def __init__(self, args=(), **properties):
        super().__init__(**properties)
        self.d: dict = {}
        self.queue, self.at, self.told, self.answer_id = [], 0, None, None
        self.began, self.seconds, self.speaking = 0.0, 0, False
        self.areas_panel.add_event_handler("x-open", self._sit)
        self.all_panel.add_event_handler("x-open", self._one)
        self.answers_panel.add_event_handler("x-open", self._read)
        state.set_control_attr(self.answer_box, "maxlength", "6000")
        state.set_control_attr(self.answer_box, "aria-label", "Your answer")
        self._load()
        if args and args[0] in ("mixed", "strategy", "people", "conflict"):
            self._sit(args[0])

    def _part(self, name):
        for p in ("index_part", "ask_part", "read_part"):
            getattr(self, p).visible = p == name
        self.clock.interval = 0
        window.scrollTo(0, 0)

    def _load(self):
        d = anvil.server.call("get_room")
        self.d = d
        me = d["signed_in"]
        rows = [{"id": a["id"], "title": a["name"], "sub": a["line"], "val": "%d%%" % a["avg"] if a["avg"] is not None else ("Not tried" if me else "8 questions"), "hot": a["avg"] is not None and a["avg"] < 60} for a in d["areas"]]
        self.areas_panel.items = rows + [{"id": "mixed", "title": "One of each", "sub": "How a real panel does it: you never know who speaks next.", "val": "3 questions"}]
        tried = [a for a in d["areas"] if a["avg"] is not None]
        low = min(tried, key=lambda a: a["avg"]) if tried else None
        n = self.dom_nodes
        n["weak"].hidden = low is None or low["avg"] >= 80
        if low:
            px.set_text(n["weak_text"], "By your own ticks, %s is the weakest: %d%% of what a panel listens for. Read next: " % (low["name"].lower(), low["avg"]))
            px.set_text(n["weak_link"], low["module"]["title"])
            n["weak_link"].setAttribute("href", "#module/" + low["module"]["id"])
        self.talks_panel.items = [{"href": "#talk/" + t["id"], "title": t["title"], "sub": t["line"], "val": "%d min" % t["minutes"]} for t in talkkit.TALKS]
        names = {a["id"]: a["name"] for a in d["areas"]}
        self.all_panel.items = [{"id": q["id"], "title": q["ask"], "sub": names[q["area"]], "val": "Answered" if q["times"] else ""} for q in d["questions"]]
        self.gaps_box.visible = bool(me and d["gaps"])
        self.gaps_panel.items = [{"href": "#stories", "title": g["name"], "sub": g["ask"], "val": "Write one"} for g in d["gaps"][:4]]
        self.answers_box.visible = bool(me and d["answers"])
        self.answers_panel.items = [{"id": a["id"], "title": a["ask"], "sub": "%s · %s" % (px.date(a["created"], "short"), "spoken" if a["spoken"] else "written"), "val": "%d%%" % a["score"]} for a in d["answers"][:12]]
        self.guest_note.visible = not me
        n["src"].setAttribute("href", d["source"]["url"])
        self._part("index_part")

    # ---- choosing: the questions you have answered least come first
    def _sit(self, id, **event_args):
        qs = self.d["questions"]
        if id == "mixed":
            picked = [self._least([q for q in qs if q["area"] == a["id"]], 1)[0] for a in self.d["areas"]]
        else:
            picked = self._least([q for q in qs if q["area"] == id], IN_A_ROW)
        self.queue, self.at = picked, 0
        self._ask()

    def _least(self, qs, k):
        mixed = sorted(qs, key=lambda q: (q["times"], window.Math.random()))
        return mixed[:k]

    def _one(self, id, **event_args):
        self.queue, self.at = [q for q in self.d["questions"] if q["id"] == id], 0
        self._ask()

    # ---- one question
    def _ask(self):
        q, n = self.queue[self.at], self.dom_nodes
        name = [a["name"] for a in self.d["areas"] if a["id"] == q["area"]][0]
        px.set_text(n["where"], "%sQuestion %d of %d" % (name + ". ", self.at + 1, len(self.queue)) if len(self.queue) > 1 else name)
        px.set_text(n["ask"], q["ask"])
        self.told, self.speaking, self.seconds = None, False, 0
        self.answer_box.text = ""
        self.answer_box.enabled = True
        fits = [s["title"] for s in self.d["stories"] if q["theme"] in s["themes"]]
        self.fits_box.visible = bool(self.d["signed_in"])
        px.set_text(n["fits"], "Your stories that fit: " + "; ".join(fits) + "." if fits else "You have no story for this kind of question yet.")
        n["fits_link"].hidden = bool(fits)
        self.answer_part.visible, self.told_part.visible = True, False
        self.talk_button.visible, self.done_button.text = True, "I have finished"
        self.answer_field.visible = True
        px.set_text(n["hint"], "Write it as you would say it, or say it aloud. The clock is soft: about two and a half minutes. Nothing you say is recorded.")
        self._part("ask_part")
        self.began = float(window.Date.now())
        self._tick()
        self.clock.interval = 1
        state.focus(self.answer_box)

    def _tick(self):
        self.seconds = int((float(window.Date.now()) - self.began) / 1000)
        n = self.dom_nodes
        px.set_text(n["time"], "%d:%02d" % (self.seconds // 60, self.seconds % 60))
        n["time"].className = "jb-time over" if self.seconds > SOFT else "jb-time"

    @handle("clock", "tick")
    def clock_tick(self, **event_args):
        self._tick()

    @handle("talk_button", "click")
    def talk_button_click(self, **event_args):
        self.speaking, self.began = True, float(window.Date.now())
        self.talk_button.visible, self.answer_field.visible = False, False
        px.set_text(self.dom_nodes["hint"], "Speak now, standing up if you can. The clock has started again.")
        self._tick()
        state.focus(self.done_button)

    @handle("done_button", "click")
    def done_button_click(self, **event_args):
        self._tick()
        q = self.queue[self.at]
        r = state.call("reveal_room", q["id"], self.answer_box.text or "", self.seconds if self.speaking else 0)
        if not r:
            return
        self.clock.interval = 0
        self._tell(r["told"], None)

    def _tell(self, t, points):
        n = self.dom_nodes
        self.told = t
        self.answer_box.enabled = False
        self.answer_part.visible = False
        px.set_text(n["really"], t["really"])
        px.set_text(n["then"], t["then"])
        self.flags_panel.items = [{"text": x, "tone": "bad"} for x in t["flags"]]
        self.rubric.items = t["listen"]
        px.set_text(n["took"], self._took())
        n["mod"].setAttribute("href", "#module/" + t["module"]["id"])
        px.set_text(n["mod"], t["module"]["title"])
        me, last = self.d["signed_in"], self.at + 1 >= len(self.queue)
        self.save_button.visible = me
        self.save_button.text = "Save and finish" if last else "Save, next question"
        self.next_button.text = ("Finish" if last else "Next question") if not me else ("Finish without saving" if last else "Next without saving")
        self.next_button.role = ["btn", "btn-ghost"] if me else ["btn", "btn-primary"]
        self.guest_line.visible = not me
        self.told_part.visible = True
        n["told_head"].scrollIntoView(px.js({"block": "start", "behavior": "auto"}))
        n["told_head"].focus()

    def _took(self):
        s = self.seconds
        words = "" if self.speaking else " and %d words" % len((self.answer_box.text or "").split())
        note = "Long: they stopped listening somewhere." if s > 210 else "Short: they will have to ask for the rest." if self.speaking and s < 45 else ""
        return ("You took %d:%02d%s. %s" % (s // 60, s % 60, words, note)).strip()

    def _next(self):
        if self.at + 1 >= len(self.queue):
            self._load()
            return
        self.at += 1
        self._ask()

    @handle("save_button", "click")
    def save_button_click(self, **event_args):
        self.save_button.enabled = False
        r = state.call("save_room_answer", self.queue[self.at]["id"], self.answer_box.text or "", self.speaking, self.seconds, self.rubric.value(), px.today())
        self.save_button.enabled = True
        if r:
            state.toast("Saved: %d%% of what they listen for · +%d XP" % (r["answer"]["score"], r["xp_gained"]), "ok")
            self._next()

    @handle("next_button", "click")
    def next_button_click(self, **event_args):
        self._next()

    @handle("leave_button", "click")
    @handle("back_button", "click")
    def leave_button_click(self, **event_args):
        if self.ask_part.visible and len((self.answer_box.text or "").strip()) > 40 and not confirm("What you wrote here isn't saved.", title="Leave the room?", buttons=[("Stay", False), ("Leave", True)]):
            return
        self._load()

    # ---- an answer from before
    def _read(self, id, **event_args):
        r = state.call("get_room_answer", id)
        if not r:
            return
        a, n = r["answer"], self.dom_nodes
        self.answer_id = a["id"]
        px.set_text(n["r_ask"], a["ask"])
        px.set_text(n["r_when"], "%s, %d:%02d, %s" % (px.date(a["created"], "long"), a["seconds"] // 60, a["seconds"] % 60, "spoken" if a["spoken"] else "written"))
        px.set_text(n["r_text"], a["answer"] or "You said this one aloud, so there is no text.")
        self._part("read_part")
        t = a["told"]
        self.old_rubric.visible = bool(t)
        if t:
            self.old_rubric.items = t["listen"]
            self.old_rubric.set_value(a["points"])

    @handle("delete_button", "click")
    def delete_button_click(self, **event_args):
        if confirm("It is gone for good.", title="Delete this answer?", buttons=[("Cancel", False), ("Delete", True)]) and state.call("delete_room_answer", self.answer_id):
            self._load()

    @handle("", "hide")
    def form_hide(self, **event_args):
        self.clock.interval = 0
