from anvil import *

from ._anvil_designer import LevelGapTemplate


class LevelGap(LevelGapTemplate):
    """One side of the level map: your step beside a director's. item = a row of levelkit.gaps()."""

    def __init__(self, **properties):
        super().__init__(**properties)
        x, n = self.item, getattr(self, "dom_nodes")
        n["name"].textContent = x["name"]
        n["yours"].textContent = x["yours"]
        n["theirs"].textContent = x["director"]
        n["gap"].textContent = "No gap" if not x["gap"] else "%d step%s to go" % (x["gap"], "" if x["gap"] == 1 else "s")
        n["row"].className = "jb-gap there" if not x["gap"] else "jb-gap"
        for i in range(4):
            n["s%d" % i].className = "on" if i <= x["step"] else ""
        n["theirs_row"].hidden = not x["gap"]
