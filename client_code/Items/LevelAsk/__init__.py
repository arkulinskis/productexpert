from anvil import *
import anvil.js

from ._anvil_designer import LevelAskTemplate


class LevelAsk(LevelAskTemplate):
    """One of the eight questions of the level map: four native radio buttons. item = {id, ask, steps[4], value}.
    A choice raises x-pick(id, step)."""

    def __init__(self, **properties):
        super().__init__(**properties)
        x, n = self.item, getattr(self, "dom_nodes")
        n["ask"].textContent = x["ask"]
        for i in range(4):
            r = n["r%d" % i]
            r.name = "lv-" + x["id"]
            r.value = str(i)
            r.checked = x.get("value") == i
            n["t%d" % i].textContent = x["steps"][i]
            r.addEventListener("change", anvil.js.report_exceptions(self._pick))

    def _pick(self, event):
        self.parent.raise_event("x-pick", id=self.item["id"], step=int(event.currentTarget.value))
