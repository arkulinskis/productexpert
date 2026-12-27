import anvil.server
from anvil import *

from ._anvil_designer import LevelTemplate
from ... import levelkit as V
from ... import px, state


class Level(LevelTemplate):
    """#level: eight questions about the size of the job you do now, beside what we describe as a director's, and the three
    modules to do first. Worked out in the browser by levelkit.py; the page says how. No forecast about jobs."""

    def __init__(self, args=(), **properties):
        super().__init__(**properties)
        self.d = anvil.server.call("get_level")
        saved = state.store_get("level_answers")
        self.answers = {}
        if saved:
            for s in V.SIDES:
                try:
                    v = saved[s["id"]]
                except Exception:
                    v = None
                if v is not None:
                    self.answers[s["id"]] = v
        elif self.d["maps"]:
            self.answers = dict(self.d["maps"][0]["answers"])
        self.answers = V.clean(self.answers)
        self.ask_panel.add_event_handler("x-pick", self._pick)
        self.maps_panel.add_event_handler("x-open", self._old)
        self.how_panel.items = [{"text": t, "tone": ""} for t in V.HOW]
        self.dom_nodes["src"].setAttribute("href", V.SOURCE["url"])
        px.set_text(self.dom_nodes["src"], V.SOURCE["label"])
        px.set_text(self.dom_nodes["src_when"], "Opened %s. Other companies draw the line elsewhere." % V.SOURCE["checked"])
        if len(self.answers) == len(V.SIDES):
            self._result()
        else:
            self._questions()

    def _questions(self):
        self.ask_part.visible, self.result_part.visible = True, False
        self.ask_panel.items = [dict(s, value=self.answers.get(s["id"])) for s in V.SIDES]
        self._left()

    def _left(self):
        left = len(V.SIDES) - len(self.answers)
        self.compare_button.enabled = left == 0
        px.set_text(self.dom_nodes["left"], "%s to go." % state.plural(left, "answer") if left else "All eight answered.")

    def _pick(self, id, step, **event_args):
        self.answers[id] = step
        state.store_set("level_answers", px.js(self.answers))
        self._left()

    @handle("compare_button", "click")
    def compare_button_click(self, **event_args):
        self._result()
        self.dom_nodes["head"].scrollIntoView(px.js({"block": "center", "behavior": "auto"}))
        self.dom_nodes["head"].focus()

    def _result(self):
        self.ask_part.visible, self.result_part.visible = False, True
        s = V.summary(self.answers)
        n = self.dom_nodes
        px.set_text(n["head"], "On %d of 8 sides you already do a director\u2019s job" % s["there"] if s["there"] else "The job is bigger than yours on all eight sides")
        px.set_text(n["sub"], "%s one step away, %s further." % (state.plural(s["near"], "side is", "sides are"), state.plural(s["far"], "is", "are") if s["far"] else "none is") if s["there"] < 8 else "By your own answers there is no gap left. Keep the proof ready: the Story Bank asks for it.")
        self.gaps_panel.items = V.gaps(self.answers, self.d["missed"])
        three = V.first_three(self.answers, self.d["done"], self.d["missed"])
        mods = self.d["modules"]
        self.mods_panel.items = [{"id": x["module"], "title": mods[x["module"]]["title"], "track": "For: %s%s" % (x["name"].lower(), "" if x["gap"] else " (no gap, but not done yet)")} for x in three]
        self.no_mods.visible = not three
        me = self.d["signed_in"]
        self.save_button.visible = me
        self.guest_line.visible = not me
        maps = self.d["maps"]
        self.maps_box.visible = bool(maps)
        self.maps_panel.items = [{"id": m["id"], "title": px.date(m["created"], "long"), "sub": "A director\u2019s scope on %d of 8" % V.summary(m["answers"])["there"], "val": "Delete"} for m in maps]

    @handle("change_button", "click")
    def change_button_click(self, **event_args):
        self._questions()

    @handle("save_button", "click")
    def save_button_click(self, **event_args):
        r = state.call("save_level", self.answers)
        if r:
            state.toast("Kept, only for you", "ok")
            self.d = anvil.server.call("get_level")
            self._result()
            self.save_button.visible = False

    def _old(self, id, **event_args):
        if confirm("It is gone for good.", title="Delete this map?", buttons=[("Cancel", False), ("Delete", True)]) and state.call("delete_level", id):
            self.d = anvil.server.call("get_level")
            self._result()
