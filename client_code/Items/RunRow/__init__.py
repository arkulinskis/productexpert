from anvil import *

from ._anvil_designer import RunRowTemplate
from ... import pfmodel as P
from ... import px, state


class RunRow(RunRowTemplate):
    """One of the member's Portfolio runs. item = a run from get_portfolio. Delete raises x-delete(run_id)."""

    def __init__(self, **properties):
        super().__init__(**properties)
        x, n = self.item, self.dom_nodes
        n["a"].setAttribute("href", "#portfolio/" + x["id"])
        n["title"].textContent = x["title"]
        n["sub"].textContent = ("Finished: %s. " % P.money(x["value"] or 0) if x["done"] else "Quarter %d of %d. " % (x["q"], x["quarters"])) + px.date(x["updated"], "short")
        state.set_control_attr(self.delete_button, "aria-label", "Delete this run of " + x["title"])

    @handle("delete_button", "click")
    def delete_button_click(self, **event_args):
        self.parent.raise_event("x-delete", run_id=self.item["id"])
