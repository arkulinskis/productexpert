from anvil import *
import anvil.js

from ._anvil_designer import ThemeRowTemplate


class ThemeRow(ThemeRowTemplate):
    """A theme of the behavioural round and how many stories answer it. item = {id, name, ask, count}. A click raises
    x-practise(theme)."""

    def __init__(self, **properties):
        super().__init__(**properties)
        t, n = self.item, self.dom_nodes
        n["name"].textContent, n["ask"].textContent = t["name"], t["ask"]
        n["n"].textContent = str(t["count"])
        n["b"].className = "th-row" if t["count"] else "th-row gap"
        n["b"].setAttribute("aria-label", "%s: %s. Practise the question." % (t["name"], "no story yet" if not t["count"] else "%d stories" % t["count"]))
        n["b"].addEventListener("click", anvil.js.report_exceptions(self._go))

    def _go(self, event):
        self.parent.raise_event("x-practise", theme=self.item["id"])
