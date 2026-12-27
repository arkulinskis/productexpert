from anvil import *
import anvil.js
from anvil.js import window

from ._anvil_designer import LineRowTemplate


class LineRow(LineRowTemplate):
    """One line of a list: a link (item has href) or a button that raises x-open(id) on the panel.
    item = {id, title, sub, val, href, hot}: val is the short text on the right, hot makes it red."""

    def __init__(self, **properties):
        super().__init__(**properties)
        x = self.item
        doc = window.document
        el = doc.createElement("a" if x.get("href") else "button")
        el.className = "jb-line"
        if x.get("href"):
            el.setAttribute("href", x["href"])
        else:
            el.setAttribute("type", "button")
            el.addEventListener("click", anvil.js.report_exceptions(self._go))
        grow = doc.createElement("span")
        grow.className = "grow"
        for tag, key in (("b", "title"), ("small", "sub")):
            if x.get(key):
                node = doc.createElement(tag)
                node.textContent = x[key]
                grow.appendChild(node)
        el.appendChild(grow)
        if x.get("val"):
            v = doc.createElement("span")
            v.className = "jb-val hot" if x.get("hot") else "jb-val"
            v.textContent = x["val"]
            el.appendChild(v)
        self.dom_nodes["row"].appendChild(el)

    def _go(self, event):
        self.parent.raise_event("x-open", id=self.item["id"])
