from anvil import *

from ._anvil_designer import CompanyRowTemplate


class CompanyRow(CompanyRowTemplate):
    """A company to steer. item = a scenario from get_portfolio {id, title, blurb, quarters, people, locked, button}.
    Start raises x-start(scn, locked) on the panel."""

    def __init__(self, **properties):
        super().__init__(**properties)
        x, n = self.item, self.dom_nodes
        n["title"].textContent, n["blurb"].textContent = x["title"], x["blurb"]
        n["facts"].textContent = "%d quarters, about %d minutes%s" % (x["quarters"], x["quarters"] * 3, ". Lifetime access" if x["locked"] else "")
        self.start_button.text = x["button"]
        if x["button"] != "Start" or x["locked"]:
            self.start_button.role = ["btn"]

    @handle("start_button", "click")
    def start_button_click(self, **event_args):
        self.parent.raise_event("x-start", scn=self.item["id"], locked=self.item["locked"])
