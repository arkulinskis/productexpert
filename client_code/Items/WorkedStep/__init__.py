from anvil import *

from ._anvil_designer import WorkedStepTemplate


class WorkedStep(WorkedStepTemplate):
    """One numbered step of a module's worked example. item = {n, text}."""

    def __init__(self, **properties):
        super().__init__(**properties)
        self.dom_nodes["n"].textContent = str(self.item.get("n") or "")
        self.dom_nodes["text"].textContent = self.item.get("text") or ""
