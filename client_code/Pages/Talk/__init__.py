from anvil import *
from anvil.js import window

from ._anvil_designer import TalkTemplate
from ... import px, router, state, talkkit as T, wordcheck

ACAS = "https://www.acas.org.uk/performance-management/problems-with-an-employees-performance"
NAMES = {"open": "They tell you the truth", "clear": "They know what comes next", "fair": "Treated properly"}


class Talk(TalkTemplate):
    """#talk/<id>: a hard conversation with someone who reports to you. You choose each sentence; they answer by the rules in
    talkkit.py (nothing random, no AI). Afterwards: how it ended, what every sentence did, and the message you write next,
    with plain checks. It plays in the browser; members can keep it (save_talk), only for themselves."""

    def __init__(self, args=(), **properties):
        super().__init__(**properties)
        self.path, self.runs = [], []
        self.talk: dict = (T.TALK.get(args[0]) or {}) if args else {}
        self.old_id = None
        self.play_part.visible, self.after_part.visible, self.brief_part.visible, self.missing_part.visible = False, False, False, not self.talk
        if not self.talk:
            return
        t, n = self.talk, self.dom_nodes
        px.title(t["title"])
        px.set_text(n["head"], t["title"])
        px.set_text(n["lead"], t["line"])
        self.brief_panel.items = t["brief"]
        px.set_text(n["goal"], t["goal"])
        px.set_text(n["meta"], "With %s. %d turns, about %d minutes." % (t["with"], T.length(t), t["minutes"]))
        self.rules_panel.items = [list(r) for r in T.RULES]
        n["acas"].hidden = t["id"] != "dana"
        n["acas_link"].setAttribute("href", ACAS)
        self.say_panel.add_event_handler("x-say", self._say)
        self.runs_panel.add_event_handler("x-open", self._old)
        state.set_control_attr(self.message_box, "maxlength", "3000")
        self._brief()

    def _brief(self):
        self.brief_part.visible, self.play_part.visible, self.after_part.visible = True, False, False
        if state.me():
            d = state.call("get_talks")
            self.runs = [r for r in d["items"] if r["talk"] == self.talk["id"]] if d else []
        self.runs_box.visible = bool(self.runs)
        self.runs_panel.items = [{"id": r["id"], "title": r["ending"], "sub": px.date(r["created"], "long")} for r in self.runs]

    @handle("start_button", "click")
    @handle("again_button", "click")
    def start_button_click(self, **event_args):
        self.path = []
        self.brief_part.visible, self.after_part.visible, self.play_part.visible = False, False, True
        self._draw()
        window.scrollTo(0, 0)

    def _say(self, id, **event_args):
        self.path = self.path + [id]
        self._draw()

    def _draw(self):
        r, n = T.play(self.talk["id"], self.path), self.dom_nodes
        if r["done"]:
            self._after(r)
            return
        now = r["now"]
        self.turns_panel.items = r["turns"]
        px.set_text(n["count"], "Turn %d of %d" % (len(r["turns"]) + 1, T.length(self.talk)))
        px.set_text(n["stage"], now["stage"])
        n["stage"].hidden = not now["stage"]
        px.set_text(n["who"], now["who"])
        px.set_text(n["text"], now["text"])
        self.say_panel.items = now["options"]
        self.undo_button.visible = bool(self.path)
        if self.path:
            n["now"].focus(px.js({"preventScroll": True}))
            n["now"].scrollIntoView(px.js({"block": "center", "behavior": "auto"}))

    @handle("undo_button", "click")
    def undo_button_click(self, **event_args):
        self.path = self.path[:-1]
        self._draw()

    def _after(self, r, message="", old=False):
        n = getattr(self, "dom_nodes")
        self.brief_part.visible, self.play_part.visible, self.after_part.visible = False, False, True
        px.set_text(n["end_head"], r["ending"]["head"])
        px.set_text(n["end_text"], r["ending"]["text"])
        for k in T.KEYS:
            px.set_text(n["m_" + k], "%d of %d" % (r["state"][k], T.TOP))
            n["b_" + k].style.width = "%d%%" % int(round(100.0 * r["state"][k] / T.TOP))
        self.review_panel.items = [dict(t, open=True) for t in r["turns"]]
        w = self.talk["write"]
        px.set_text(n["w_ask"], w["ask"])
        px.set_text(n["w_who"], w["who"])
        px.set_text(n["model"], w["model"])
        self.model_box.visible = False
        self.message_box.text = message
        me = bool(state.me())
        self.save_button.visible = me and not old
        self.save_button.enabled = True
        self.delete_button.visible = old
        self.guest_line.visible = not me
        self._check()
        window.scrollTo(0, 0)

    @handle("message_box", "change")
    def message_box_change(self, **event_args):
        self._check()

    def _check(self):
        text = (self.message_box.text or "").strip()
        self.checks_panel.items = wordcheck.checks(text, self.talk["write"]["rules"]) if len(text) >= 10 else []
        self.model_button.enabled = len(text) >= T.MESSAGE_MIN
        px.set_text(self.dom_nodes["checks_note"], "Each line counts a word or a date. It can tell you what is missing, not whether the message is kind: read it once as the person who gets it." if len(text) >= 10 else
                    "Write first. Then you can compare it with an example.")

    @handle("model_button", "click")
    def model_button_click(self, **event_args):
        self.model_box.visible = True

    @handle("save_button", "click")
    def save_button_click(self, **event_args):
        self.save_button.enabled = False
        r = state.call("save_talk", self.talk["id"], self.path, self.message_box.text or "", px.today())
        if r:
            state.toast("Kept, only for you · +%d XP" % r["xp_gained"], "ok")
            self.save_button.visible = False
        self.save_button.enabled = True

    # ---- a talk from before
    def _old(self, id, **event_args):
        r = state.call("get_talk", id)
        if not r:
            return
        self.old_id, self.path = id, r["run"]["path"]
        played = T.play(self.talk["id"], self.path)
        if not played.get("ok") or not played["done"]:   # the lines were changed since
            state.toast("The lines of this talk have changed since, so only your message is left: " + (r["run"]["message"] or "none"), "error")
            return
        self._after(played, r["run"]["message"], old=True)

    @handle("delete_button", "click")
    def delete_button_click(self, **event_args):
        if confirm("It is gone for good.", title="Delete this talk?", buttons=[("Cancel", False), ("Delete", True)]) and state.call("delete_talk", self.old_id):
            self._brief()
