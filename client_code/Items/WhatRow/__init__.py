from anvil import *

from ._anvil_designer import WhatRowTemplate


class WhatRow(WhatRowTemplate):
    """One thing that happened in a Portfolio quarter. item = {text, tone}."""

    def __init__(self, **properties):
        super().__init__(**properties)
        self.dom_nodes["row"].textContent = self.item["text"]
        self.dom_nodes["row"].className = "wh-row " + self.item["tone"]
