from anvil import *

from ._anvil_designer import CheckRowTemplate


class CheckRow(CheckRowTemplate):
    """One plain check on a story. item = {ok, text} from storykit.checks()."""

    def __init__(self, **properties):
        super().__init__(**properties)
        ok = self.item["ok"]
        self.dom_nodes["text"].textContent = self.item["text"]
        self.dom_nodes["ic"].className = "ic ic-check" if ok else "ic ic-alert"
        self.dom_nodes["row"].className = "ck-line ok" if ok else "ck-line todo"
