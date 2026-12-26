from anvil import *
import anvil.js
from anvil.js import window

from ._anvil_designer import LandscapeTemplate
from ... import pfmodel as P
from ... import px


class Landscape(LandscapeTemplate):
    """The portfolio landscape. show_view() may be called before or after the component is on the page. pickable = the
    labels are buttons that raise `pick(bet)`; set it before the first show."""

    def __init__(self, **properties):
        self.pickable = False
        self._scene = None
        self._data: dict = {}
        super().__init__(**properties)
        self._pick_fn = anvil.js.report_exceptions(self._pick)
        self.add_event_handler("show", self._on_show)
        self.add_event_handler("hide", self._on_hide)

    def show_view(self, v, alloc=None, sel=None, fc=None):
        bets, fc = [], fc or {}
        scn = P.SCN[v["scn"]]
        biggest = max(p["build"] for p in scn["bets"])
        for x in v["bets"]:
            n = int((alloc or {}).get(x["id"], x["people"]) or 0) if alloc is not None else x["people"]
            b = {"id": x["id"], "kind": x["kind"], "short": x["short"], "people": n, "fresh": max(0, n - x["people"]),
                 "low": bool((fc.get(x["id"]) or {}).get("low"))}
            if x["kind"] in ("bet", "plat"):
                b.update({"test": x["tested"] / x["test"] if x["test"] else 1, "build": x["built"] / x["build"], "size": x["build"] / float(biggest),
                          "known": x["known"], "shipped": bool(x["shipped"])})
            bets.append(b)
        used = sum(b["people"] for b in bets)
        rate = max(0.0, min(1.0, (v["base"] / float(scn["base"]) - 0.8) / 0.6))
        self._data = {"bets": bets, "bench": max(0, v["people"] - used) if alloc is not None else 0, "debt": v["debt"], "rate": rate, "sel": sel}
        self._still()
        if self._scene is not None:
            self._scene.set(px.js(self._data))

    def _still(self):
        """The flat version: a bar of finished work and the number of people for each piece."""
        rows, bets = [], list(self._data["bets"])
        rate = float(self._data["rate"])
        for b in bets:
            done = 1 if b.get("shipped") else (0.14 * b["test"] + 0.86 * b["build"]) if "build" in b else rate
            rows.append('<div class="pf-flat%s"><i style="height:%d%%"></i><b>%d</b><span>%s</span></div>' % (" no" if b.get("known") is False else "", int(8 + 92 * done), b["people"], b["short"]))
        self.dom_nodes["still"].innerHTML = "".join(rows)

    def _on_show(self, **event_args):
        if self._scene is None and window.get("PX") and window.PX.get("landscape"):
            self._scene = window.PX.landscape(self.dom_nodes["box"], self._pick_fn if self.pickable else None)
            if self._data:
                self._scene.set(px.js(self._data))

    def _on_hide(self, **event_args):
        if self._scene is not None:
            self._scene.dispose()
            self._scene = None

    def _pick(self, bet):
        self.raise_event("pick", bet=str(bet))
