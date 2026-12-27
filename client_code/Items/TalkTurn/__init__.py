from anvil import *

from ._anvil_designer import TalkTurnTemplate


class TalkTurn(TalkTurnTemplate):
    """One turn of a hard conversation (#talk). item = {who, text, stage, you, why, moves, open}; open shows what the reply
    did (only after the talk is over)."""

    def __init__(self, **properties):
        super().__init__(**properties)
        t, n = self.item, self.dom_nodes
        n["stage"].textContent, n["who"].textContent, n["text"].textContent = t["stage"], t["who"], t["text"]
        n["stage"].hidden = not t["stage"]
        n["you"].textContent = t.get("you") or ""
        n["you_row"].hidden = not t.get("you")
        n["why_box"].hidden = not t.get("open")
        if t.get("open"):
            n["why"].textContent = t["why"]
            n["moves"].textContent = " · ".join(["%s %s%d" % (SHORT.get(k, k), "+" if v > 0 else "\u2212", abs(v)) for k, v in t["moves"]]) or ("Good, and there was nothing left to gain" if t.get("full") else "Nothing moved")


SHORT = {"open": "Tells you the truth", "clear": "Knows what comes next", "fair": "Treated properly"}
