from anvil import *

from ._anvil_designer import AdminCommentsTemplate
from ... import px, state


class AdminComments(AdminCommentsTemplate):
    """Admin -> Comments: reported and hidden comments first, then the newest (Teardowns.admin_comments)."""

    def __init__(self, **properties):
        super().__init__(**properties)
        self.items_panel.add_event_handler("x-judge", self._judge)
        self._load()

    def _load(self):
        d = state.call("admin_comments")
        if not d:
            return
        n = self.dom_nodes
        px.set_text(n["head"], "%s waiting for you" % state.plural(d["waiting"], "comment") if d["waiting"] else "Nothing is waiting for you")
        px.set_text(n["last"], "Teardowns are written up to the week of %s. After that the newest stays on top until more are added in content_teardowns.py." % px.date(d["last"], "long"))
        self.items_panel.items = d["items"]

    def _judge(self, id, keep, **event_args):
        if not keep and not confirm("The author doesn\u2019t get a message.", title="Remove this comment for good?", buttons=[("Cancel", False), ("Remove", True)]):
            return
        if state.call("admin_judge_comment", id, keep):
            self._load()
