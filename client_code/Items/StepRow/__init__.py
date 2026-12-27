from anvil import *
import anvil.js

from ._anvil_designer import StepRowTemplate


class StepRow(StepRowTemplate):
    """A line of the budget lab with a minus and a plus. item = {id, kind ("team" or "spend"), name, line, end}. Buttons raise
    x-step(kind, id, up) and x-end(id, on); show() writes the numbers in place, so the keyboard focus stays where it is."""

    def __init__(self, **properties):
        super().__init__(**properties)
        x, n = self.item, self.dom_nodes
        n["name"].textContent, n["line"].textContent = x["name"], x["line"]
        n["less"].setAttribute("aria-label", ("One person fewer in " if x["kind"] == "team" else "Cut less from ") + x["name"])
        n["more"].setAttribute("aria-label", ("One person more in " if x["kind"] == "team" else "Cut more from ") + x["name"])
        n["less"].addEventListener("click", anvil.js.report_exceptions(self._less))
        n["more"].addEventListener("click", anvil.js.report_exceptions(self._more))
        n["end_row"].hidden = not x.get("end")
        n["end_name"].textContent = "End this product"
        n["end"].addEventListener("change", anvil.js.report_exceptions(self._end))

    def _less(self, event):
        self.parent.raise_event("x-step", kind=self.item["kind"], id=self.item["id"], up=False)

    def _more(self, event):
        self.parent.raise_event("x-step", kind=self.item["kind"], id=self.item["id"], up=True)

    def _end(self, event):
        self.parent.raise_event("x-end", id=self.item["id"], on=bool(self.dom_nodes["end"].checked))

    def show(self, value, text, low, ended, can_less, can_more):
        n = self.dom_nodes
        n["value"].textContent, n["text"].textContent = value, text
        n["row"].className = "bt-row jb-step low" if low else "bt-row jb-step"
        n["end"].checked = ended
        n["less"].disabled, n["more"].disabled = not can_less, not can_more
