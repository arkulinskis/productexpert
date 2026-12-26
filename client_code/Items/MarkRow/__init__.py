from anvil import *

from ._anvil_designer import MarkRowTemplate
from ... import px


class MarkRow(MarkRowTemplate):
    """One reader's words. item = a mark from my_second_reads."""

    def __init__(self, **properties):
        super().__init__(**properties)
        m, n = self.item, self.dom_nodes
        n["who"].textContent = "%s, %s" % (m["reader"], px.date(m["created"], "short"))
        n["missing"].textContent = "Missing or unclear: " + m["missing"]
        n["strong"].textContent = "Strongest: " + m["strong"] if m["strong"] else ""
        n["strong"].hidden = not m["strong"]
