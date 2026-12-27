from anvil import *

from ._anvil_designer import NoteCardTemplate
from ... import px


class NoteCard(NoteCardTemplate):
    """One interview with someone who hires product directors. item = {name, role, answers: [{q, a}], month}."""

    def __init__(self, **properties):
        super().__init__(**properties)
        x, n = self.item, self.dom_nodes
        n["name"].textContent, n["role"].textContent = x["name"], x["role"]
        n["when"].textContent = "Shown with their permission, %s" % px.date(x["month"], "month") if x.get("month") else "Shown with their permission"
        self.answers_panel.items = [[a["q"], a["a"]] for a in x["answers"]]
