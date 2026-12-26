from anvil import *
import anvil.js

from ._anvil_designer import BetRowTemplate
from ... import pfmodel as P


class BetRow(BetRowTemplate):
    """One piece of work in the Portfolio plan: its facts, how many people, and what this quarter would do. item = a bet
    from pfmodel.view() plus {max}. The page keeps the numbers: a change raises x-people(bet, n) on the panel and the
    page answers with update(), so the slider being dragged is never rebuilt."""

    def __init__(self, **properties):
        super().__init__(**properties)
        x = self.item
        x["_form"] = self
        self._n = 0
        n = self.dom_nodes
        n["name"].textContent = x["name"]
        n["line"].textContent = self._facts(x)
        tag = self._tag(x)
        n["tag"].textContent = tag
        n["tag"].hidden = not tag
        n["range"].setAttribute("max", str(x["max"]))
        n["range"].setAttribute("aria-label", "People on " + x["name"])
        n["minus"].setAttribute("aria-label", "One person fewer on " + x["name"])
        n["plus"].setAttribute("aria-label", "One person more on " + x["name"])
        n["range"].addEventListener("input", anvil.js.report_exceptions(self._drag))
        n["minus"].addEventListener("click", anvil.js.report_exceptions(self._less))
        n["plus"].addEventListener("click", anvil.js.report_exceptions(self._more))

    def _facts(self, x):
        if x["kind"] == "bet" and not x["shipped"]:
            return "%s %s a quarter if it works%s. Best before the end of quarter %d." % (
                x["line"], P.money(x["pay"]), "" if x["known"] is not None else ", a %d in 100 chance" % round(x["chance"] * 100), x["by"])
        return x["line"]

    def _tag(self, x):
        if x.get("shipped"):
            return "Shipped"
        if x.get("known") is True:
            return "Test said yes"
        if x.get("known") is False:
            return "Test said no"
        return ""

    def update(self, n, fc, free):
        self._n = n
        d = self.dom_nodes
        if str(d["range"].value) != str(n):
            d["range"].value = str(n)
        d["out"].textContent = str(n)
        d["range"].setAttribute("aria-valuetext", "%d people" % n)
        d["minus"].disabled = n <= 0
        d["plus"].disabled = free <= 0
        d["fc"].textContent = fc["text"]
        self.row.classes["low"] = bool(fc["low"])

    def select(self, on, scroll=False):
        self.row.classes["on"] = on
        if on and scroll:
            anvil.js.get_dom_node(self).scrollIntoView(anvil.js.window.Object.assign(anvil.js.window.Object(), {"block": "center", "behavior": "smooth"}))
            self.dom_nodes["range"].focus({"preventScroll": True})

    def _ask(self, n):
        self.parent.raise_event("x-people", bet=self.item["id"], n=n)

    def _drag(self, event):
        self._ask(int(self.dom_nodes["range"].value))

    def _less(self, event):
        self._ask(self._n - 1)

    def _more(self, event):
        self._ask(self._n + 1)
