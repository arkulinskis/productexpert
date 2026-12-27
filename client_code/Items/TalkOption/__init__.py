from anvil import *
import anvil.js

from ._anvil_designer import TalkOptionTemplate


class TalkOption(TalkOptionTemplate):
    """Something you can say in a hard conversation. item = {id, text}. A click raises x-say(id)."""

    def __init__(self, **properties):
        super().__init__(**properties)
        self.dom_nodes["b"].textContent = self.item["text"]
        self.dom_nodes["b"].addEventListener("click", anvil.js.report_exceptions(self._say))

    def _say(self, event):
        self.parent.raise_event("x-say", id=self.item["id"])
