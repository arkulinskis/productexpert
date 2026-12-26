from anvil import *

from ._anvil_designer import PlanBarTemplate


class PlanBar(PlanBarTemplate):
    """One plan's result in the Portfolio debrief. item = {name, text, pct (0-100, where the dot sits), you}."""

    def __init__(self, **properties):
        super().__init__(**properties)
        x, n = self.item, self.dom_nodes
        n["name"].textContent, n["val"].textContent = x["name"], x["text"]
        n["bar"].style.left = "%.1f%%" % x["pct"]
        n["row"].className = "pb-row you" if x["you"] else "pb-row"
