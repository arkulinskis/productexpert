from anvil import *

from ._anvil_designer import PlanCompareTemplate


class PlanCompare(PlanCompareTemplate):
    """One plan in the budget lab's comparison. item = {name, line, cells: [[label, value], x5], you}."""

    def __init__(self, **properties):
        super().__init__(**properties)
        x, n = self.item, getattr(self, "dom_nodes")
        n["name"].textContent, n["line"].textContent = x["name"], x["line"]
        n["row"].className = "jb-cmp you" if x.get("you") else "jb-cmp"
        for i, (label, value) in enumerate(x["cells"]):
            n["k%d" % i].textContent, n["v%d" % i].textContent = label, value
