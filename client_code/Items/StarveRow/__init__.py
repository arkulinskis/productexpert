from anvil import *

from ._anvil_designer import StarveRowTemplate
from ... import pfmodel as P


class StarveRow(StarveRowTemplate):
    """What four people fewer or more on one piece of work would have changed. item = a row of pfmodel.debrief()["starved"]."""

    def __init__(self, **properties):
        super().__init__(**properties)
        x, n = self.item, self.dom_nodes
        n["name"].textContent = x["name"]
        sub = "%d person-quarters" % x["spent"]
        if x["works"] is not None:
            sub += ". " + ("Would have worked" if x["works"] else "Would not have worked")
            sub += ", tested in quarter %d." % x["known_q"] if x["known_q"] else ", and you never found out."
        n["sub"].textContent = sub
        for key, v in (("less", -x["less"]), ("more", x["more"])):
            n[key].textContent = "no change" if abs(v) < 0.5 else ("+" if v > 0 else "") + P.money(v)
