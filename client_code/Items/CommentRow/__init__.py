from anvil import *

from ._anvil_designer import CommentRowTemplate
from ... import px, state


class CommentRow(CommentRowTemplate):
    """A member's comment under a teardown. item = {id, name, text, created, mine}. Raises x-delete(id) or x-report(id)."""

    def __init__(self, **properties):
        super().__init__(**properties)
        x, n = self.item, self.dom_nodes
        n["name"].textContent = x["name"] + (" (you)" if x["mine"] else "")
        n["when"].textContent = px.date(x["created"], "short")
        n["text"].textContent = x["text"]
        self.act_button.text = "Delete" if x["mine"] else "Report"
        state.set_control_attr(self.act_button, "aria-label", "Delete your comment" if x["mine"] else "Report the comment by " + x["name"])

    @handle("act_button", "click")
    def act_button_click(self, **event_args):
        self.parent.raise_event("x-delete" if self.item["mine"] else "x-report", id=self.item["id"])
