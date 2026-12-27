from anvil import *

from ._anvil_designer import PasteRowTemplate


class PasteRow(PasteRowTemplate):
    """One line of the one-pager checklist. item = a row of pastekit.read(): {name, found, quote, gap, rule, source, module}."""

    def __init__(self, **properties):
        super().__init__(**properties)
        x, n = self.item, self.dom_nodes
        n["row"].className = "jb-paste" if x["found"] else "jb-paste gap"
        n["ic"].className = "ic ic-check" if x["found"] else "ic ic-x"
        n["name"].textContent = x["name"]
        n["say"].textContent = "On the page" if x["found"] else "Not found"
        n["text"].textContent = (x["quote"] if x["id"] == "steps" else "\u201c" + x["quote"] + "\u201d") if x["found"] else x["gap"]
        n["rule"].textContent = "Looks for: " + x["rule"] + "."
        src = x.get("source")
        n["src"].hidden = not src
        if src:
            n["src"].textContent = src["label"]
            n["src"].setAttribute("href", src["url"])
        n["mod"].hidden = x["found"]
        n["mod"].setAttribute("href", "#module/" + x["module"])
