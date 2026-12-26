from anvil import *
import anvil.js
import anvil.media
from anvil.js import window

from ._anvil_designer import StoriesTemplate
from ... import lifetime, px, state
from ... import storykit as S

BOXES = {"title": "title_box", "situation": "situation_box", "action": "action_box", "result": "result_box", "learned": "learned_box"}


class Stories(StoriesTemplate):
    """#stories: the member's stories for behavioural rounds, which of the eight themes they cover, an editor with plain
    checks (storykit.checks) and practice against a clock. What is said aloud is never recorded or sent."""

    def __init__(self, args=(), **properties):
        super().__init__(**properties)
        self.items, self.current, self.free, self.open_bank = [], None, 4, True
        self.theme, self.began, self.seconds = None, 0, 0
        self.stories_panel.add_event_handler("x-open", self._open)
        self.themes_panel.add_event_handler("x-practise", self._practise)
        self.theme_checks = {}
        for tid, name, _ask in S.THEMES:
            c = CheckBox(text=name, role="px-check")
            self.theme_checks[tid] = c
            self.theme_flow.add_component(c)
        for key, box in BOXES.items():
            state.set_control_attr(getattr(self, box), "maxlength", str(S.LIMITS[key]))
        for key, _label, hint in S.FIELDS:
            getattr(self, BOXES[key]).placeholder = hint
        self._part("bank_part")
        self._load()

    def _part(self, name):
        for p in ("bank_part", "edit_part", "practise_part"):
            getattr(self, p).visible = p == name
        self.clock.interval = 0

    def _load(self):
        d = state.call("get_stories")
        if d:
            self.items, self.free, self.open_bank = d["items"], d["free"], d["unlocked"]
        self._bank()

    def _bank(self):
        self.stories_panel.items = self.items
        self.empty_note.visible = not self.items
        self.export_button.visible = bool(self.items)
        rows = [dict(S.THEME[t[0]], count=len([s for s in self.items if t[0] in s["themes"]])) for t in S.THEMES]
        self.themes_panel.items = rows
        gaps = len([r for r in rows if not r["count"]])
        px.set_text(self.dom_nodes["gap_head"], "You can answer all eight" if not gaps else "%d of 8 questions have no story yet" % gaps)
        self._part("bank_part")

    # ---- the editor
    @handle("new_button", "click")
    def new_button_click(self, **event_args):
        if len(self.items) >= self.free and not self.open_bank and not lifetime.gate("More than %d stories" % self.free, was_free=True):
            return
        self._edit(None)

    def _open(self, story_id, **event_args):
        self._edit(next((s for s in self.items if s["id"] == story_id), None))

    def _edit(self, story):
        self.current = story
        px.set_text(self.dom_nodes["edit_head"], "Edit the story" if story else "A new story")
        for key, box in BOXES.items():
            getattr(self, box).text = (story or {}).get(key) or ""
        for tid, c in self.theme_checks.items():
            c.checked = tid in ((story or {}).get("themes") or [])
        self.delete_button.visible = story is not None
        self._check()
        self._part("edit_part")
        window.scrollTo(0, 0)

    def _typed(self):
        d = {key: (getattr(self, box).text or "") for key, box in BOXES.items()}
        d["themes"] = [t for t, c in self.theme_checks.items() if c.checked]
        return d

    def _check(self):
        self.checks_panel.items = S.checks(self._typed())

    @handle("situation_box", "change")
    @handle("action_box", "change")
    @handle("result_box", "change")
    @handle("learned_box", "change")
    def box_change(self, **event_args):
        self._check()

    @handle("save_button", "click")
    def save_button_click(self, **event_args):
        self.save_button.enabled = False
        r = state.call("save_story", self.current["id"] if self.current else None, self._typed())
        self.save_button.enabled = True
        if r:
            state.toast("Saved", "ok")
            self._load()

    @handle("back_button", "click")
    def back_button_click(self, **event_args):
        old = {k: (self.current or {}).get(k) or "" for k in BOXES}
        now = self._typed()
        if any(now[k].strip() != old[k].strip() for k in BOXES) and not confirm("What you changed here isn't saved.", title="Leave without saving?", buttons=[("Stay", False), ("Leave", True)]):
            return
        self._bank()

    @handle("delete_button", "click")
    def delete_button_click(self, **event_args):
        if self.current and confirm("It is gone for good.", title="Delete this story?", buttons=[("Cancel", False), ("Delete", True)]) and state.call("delete_story", self.current["id"]):
            self._load()

    @handle("export_button", "click")
    def export_button_click(self, **event_args):
        anvil.media.download(BlobMedia("text/markdown", S.markdown(self.items).encode("utf-8"), name="my-story-bank.md"))

    # ---- practice
    def _practise(self, theme, **event_args):
        t, n = S.THEME[theme], self.dom_nodes
        self.theme, self.seconds = theme, 0
        px.set_text(n["p_theme"], t["name"])
        px.set_text(n["p_ask"], t["ask"])
        px.set_text(n["p_clock"], "0:00")
        px.set_text(n["p_hint"], "Say it out loud, standing up if you can. Aim for about two minutes. Nothing is recorded.")
        self.talk_actions.visible, self.review_box.visible = True, False
        self.start_button.visible, self.stop_button.visible = True, False
        self._part("practise_part")
        window.scrollTo(0, 0)

    @handle("start_button", "click")
    def start_button_click(self, **event_args):
        self.began = float(window.Date.now())
        self.start_button.visible, self.stop_button.visible = False, True
        self.clock.interval = 0.5
        state.focus(self.stop_button)

    @handle("clock", "tick")
    def clock_tick(self, **event_args):
        self.seconds = int((float(window.Date.now()) - self.began) / 1000)
        px.set_text(self.dom_nodes["p_clock"], "%d:%02d" % (self.seconds // 60, self.seconds % 60))

    @handle("stop_button", "click")
    def stop_button_click(self, **event_args):
        self.clock_tick()
        self.clock.interval = 0
        n = self.dom_nodes
        s = self.seconds
        px.set_text(n["p_hint"], "%d:%02d. %s" % (s // 60, s % 60, "Short: they will have to ask for the rest." if s < 45 else "Long: they stopped listening somewhere. Cut the setup." if s > 180 else "A good length."))
        fits = [x for x in self.items if self.theme in x["themes"]] + [x for x in self.items if self.theme not in x["themes"]]
        self.talk_actions.visible = False
        if not fits:
            self.talk_actions.visible, self.stop_button.visible = True, False
            px.set_text(n["p_hint"], str(n["p_hint"].textContent) + " You have no story in the bank yet: write this one down while it is fresh.")
            return
        self.which_box.items = [(x["title"], x["id"]) for x in fits]
        self.which_box.selected_value = fits[0]["id"]
        self.rubric.items = S.CRITERIA
        self._notes()
        self.review_box.visible = True

    @handle("which_box", "change")
    def which_box_change(self, **event_args):
        self._notes()

    def _notes(self):
        s = next((x for x in self.items if x["id"] == self.which_box.selected_value), None)
        n = self.dom_nodes
        px.set_text(n["r_title"], "Your notes: " + s["title"] if s else "")
        px.set_text(n["r_action"], s["action"] if s else "")
        px.set_text(n["r_result"], s["result"] if s else "")

    @handle("rate_button", "click")
    def rate_button_click(self, **event_args):
        r = state.call("practise_story", self.which_box.selected_value, self.rubric.value(), px.today())
        if r:
            state.toast("Saved · +%d XP" % r["xp_gained"], "ok")
            self._load()

    @handle("skip_button", "click")
    @handle("leave_button", "click")
    def leave_button_click(self, **event_args):
        self._bank()

    @handle("", "hide")
    def form_hide(self, **event_args):
        self.clock.interval = 0
