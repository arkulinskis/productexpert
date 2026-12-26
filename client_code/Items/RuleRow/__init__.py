from anvil import *

from ._anvil_designer import RuleRowTemplate


class RuleRow(RuleRowTemplate):
    """A rule of the Portfolio model. item = [name, text]."""

    def __init__(self, **properties):
        super().__init__(**properties)
        self.dom_nodes["k"].textContent, self.dom_nodes["v"].textContent = self.item[0], self.item[1]
