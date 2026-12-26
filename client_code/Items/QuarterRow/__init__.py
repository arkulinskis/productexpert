from anvil import *

from ._anvil_designer import QuarterRowTemplate


class QuarterRow(QuarterRowTemplate):
    """A played quarter in the debrief: what the learner wrote beside what followed. item = a quarter from pfmodel.replay()."""

    def __init__(self, **properties):
        super().__init__(**properties)
        x = self.item
        self.dom_nodes["q"].textContent = "Quarter %d" % x["q"]
        self.dom_nodes["why"].textContent = x["why"]
        self.what_panel.items = x["notes"]
