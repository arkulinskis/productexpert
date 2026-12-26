from anvil import *
from anvil.js import window

from ._anvil_designer import ReadRowTemplate
from ... import px, state
from ...Dialogs.ReaderLink import address


class ReadRow(ReadRowTemplate):
    """One Second Reader link with its marks, criterion by criterion beside the member's own. item = a link from
    my_second_reads. Raises x-switch(code, active) and x-delete(code) on the panel."""

    def __init__(self, **properties):
        super().__init__(**properties)
        x, n = self.item, self.dom_nodes
        n["title"].textContent = x["title"]
        got = len(x["marks"])
        n["sub"].textContent = "%s %s. %s." % ("Open, made" if x["active"] else "Switched off, made", px.date(x["created"], "short"), "No one has marked it yet" if not got else "Marked by %s" % state.plural(got, "reader"))
        self.switch_button.text = "Switch off" if x["active"] else "Switch on"
        self.copy_button.visible = x["active"]
        state.set_control_attr(self.delete_button, "aria-label", "Delete the link for " + x["title"])
        self.marks_box.visible = bool(got)
        if got:
            self.marks_panel.items = x["marks"]
            self._grid(x)

    def _cell(self, tag, text, cls=""):
        el = window.document.createElement(tag)
        el.textContent = text
        if cls:
            el.className = cls
        return el

    def _grid(self, x):
        t = window.document.createElement("table")
        head = window.document.createElement("tr")
        head.appendChild(self._cell("th", "Criterion"))
        head.appendChild(self._cell("th", "You"))
        head.appendChild(self._cell("th", "Readers"))
        t.appendChild(head)
        for i, text in enumerate(x["rubric"]):
            own = i < len(x["own"]) and bool(x["own"][i])
            yes = len([m for m in x["marks"] if i < len(m["points"]) and m["points"][i]])
            row = window.document.createElement("tr")
            row.appendChild(self._cell("td", text))
            row.appendChild(self._cell("td", "yes" if own else "no"))
            row.appendChild(self._cell("td", "%d of %d" % (yes, len(x["marks"]))))
            if own and yes * 2 < len(x["marks"]):
                row.className = "gap"
            t.appendChild(row)
        self.dom_nodes["grid"].appendChild(t)

    @handle("copy_button", "click")
    def copy_button_click(self, **event_args):
        state.copy(address(self.item["code"]), "Link copied")

    @handle("switch_button", "click")
    def switch_button_click(self, **event_args):
        self.parent.raise_event("x-switch", code=self.item["code"], active=not self.item["active"])

    @handle("delete_button", "click")
    def delete_button_click(self, **event_args):
        self.parent.raise_event("x-delete", code=self.item["code"])
