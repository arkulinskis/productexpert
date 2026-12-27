from anvil import *

from ._anvil_designer import AdminCommentRowTemplate
from ... import px


class AdminCommentRow(AdminCommentRowTemplate):
    """A teardown comment for the admin. item = {id, text, status, name, teardown, created, reports}. Raises x-judge(id, keep)."""

    def __init__(self, **properties):
        super().__init__(**properties)
        x, n = self.item, self.dom_nodes
        n["text"].textContent = x["text"]
        n["sub"].textContent = "%s, %s, under \u201c%s\u201d" % (x["name"], px.date(x["created"], "short"), x["teardown"])
        n["why"].textContent = ("Hidden. " if x["status"] == "hidden" else "Kept by you. " if x["status"] == "kept" else "") + ("Reported as: %s" % ", ".join(x["reports"]) if x["reports"] else "")
        self.keep_button.visible = x["status"] != "kept" and bool(x["reports"])

    @handle("keep_button", "click")
    def keep_button_click(self, **event_args):
        self.parent.raise_event("x-judge", id=self.item["id"], keep=True)

    @handle("drop_button", "click")
    def drop_button_click(self, **event_args):
        self.parent.raise_event("x-judge", id=self.item["id"], keep=False)
