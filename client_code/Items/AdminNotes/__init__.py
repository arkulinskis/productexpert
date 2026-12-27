import anvil.media
from anvil import *

from ._anvil_designer import AdminNotesTemplate
from ... import px, state


class AdminNotes(AdminNotesTemplate):
    """Admin -> Hiring managers: short interviews with real people. Can't be shown without the words, the way and the day of
    their permission (ManagerNotes.py). Also the question sheet to send them."""

    def __init__(self, **properties):
        super().__init__(**properties)
        self.current: dict = {}
        self.items_panel.add_event_handler("x-open", self._open)
        self._load()

    def _load(self):
        d = state.call("admin_manager_notes")
        if not d:
            return
        self.d = d
        self.items_panel.items = [{"id": x["id"], "title": x["name"], "sub": x["role"], "val": "Shown" if x["published"] else "Not shown"} for x in d["items"]]
        n = getattr(self, "dom_nodes")
        for i, q in enumerate(d["questions"]):
            px.set_text(n["q%d" % i], q)
        self._edit(None)

    def _open(self, id, **event_args):
        self._edit(next((x for x in self.d["items"] if x["id"] == id), None))

    def _edit(self, x):
        v = self.current = x or {}
        self.name_box.text, self.role_box.text = v.get("name") or "", v.get("role") or ""
        for i in range(6):
            getattr(self, "a%d_box" % i).text = v["answers"][i]["a"] if x and i < len(v["answers"]) else ""
        self.words_box.text, self.how_box.text = v.get("permission_words") or "", v.get("permission_how") or ""
        self.dom_nodes["day"].value = v.get("permission_on") or ""
        self.show_check.checked = bool(v.get("published"))
        self.delete_button.visible, self.new_button.visible = x is not None, x is not None
        px.set_text(self.dom_nodes["head"], "Change " + v["name"] if x else "Add someone")

    @handle("new_button", "click")
    def new_button_click(self, **event_args):
        self._edit(None)

    @handle("save_button", "click")
    def save_button_click(self, **event_args):
        r = state.call("admin_save_manager_note", self.current["id"] if self.current else None,
                       {"name": self.name_box.text, "role": self.role_box.text, "answers": [getattr(self, "a%d_box" % i).text or "" for i in range(6)], "permission_words": self.words_box.text, "permission_how": self.how_box.text,
                        "permission_on": str(self.dom_nodes["day"].value or ""), "published": bool(self.show_check.checked)})
        if r:
            state.toast("Saved" + (", and shown on #notes" if r["note"]["published"] else ", not shown yet"), "ok")
            self._load()

    @handle("delete_button", "click")
    def delete_button_click(self, **event_args):
        if self.current and confirm("The answers and the proof of permission are gone for good.", title="Delete this person?", buttons=[("Cancel", False), ("Delete", True)]) and state.call("admin_delete_manager_note", self.current["id"]):
            self._load()

    @handle("sheet_button", "click")
    def sheet_button_click(self, **event_args):
        lines = ["# Six questions about hiring a director of product", "", "Thank you for taking ten minutes. Short answers are best, in your own words. Leave out names of candidates and anything your company would not want public.", ""]
        for i, q in enumerate(self.d["questions"]):
            lines += ["## %d. %s" % (i + 1, q), "", "", ""]
        lines += ["## How may we show it?", "", "Your answers would appear on Product Expert (productexpert.yourupskill.com), a free training site for product managers. You see the exact text first, and you can have it taken down at any time.", "",
                  "Please write one of these back, with the date:", "", "- Yes, you can show my answers with my name and job title.", "- Yes, but only with my job title.", "- No, use them only to improve the training.", ""]
        anvil.media.download(BlobMedia("text/markdown", "\n".join(lines).encode("utf-8"), name="questions-for-hiring-managers.md"))
