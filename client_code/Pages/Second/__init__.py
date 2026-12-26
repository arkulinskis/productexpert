import anvil.server
from anvil import *
from anvil.js import window

from ._anvil_designer import SecondTemplate
from ... import lifetime, px, state


class Second(SecondTemplate):
    """#second: the member's Second Reader links and the marks that came back. #second/<code>: what the reader sees, with
    no account: the case, one answer, the criteria, two questions."""

    def __init__(self, args=(), **properties):
        super().__init__(**properties)
        self.code = args[0] if args else ""
        self.reads_panel.add_event_handler("x-switch", self._switch)
        self.reads_panel.add_event_handler("x-delete", self._delete)
        self._part("mine_part")
        if self.code:
            self._reader()
        elif state.me():
            px.set_text(self.dom_nodes["lead"], "Someone you trust marks one of your written answers, through a link. You see where they disagree with you.")
            self._load()
        else:
            px.set_text(self.dom_nodes["lead"], "Someone you trust marks one of your written answers, through a link.")
            self.empty_box.visible = True
            self.dom_nodes["empty_link"].setAttribute("href", "#auth/signup")
            px.set_text(self.dom_nodes["empty_link"], "Make a free account")

    def _part(self, name):
        for p in ("mine_part", "read_part", "note_part"):
            getattr(self, p).visible = p == name

    # ---- the member
    def _load(self):
        d = state.call("my_second_reads")
        items = d["items"] if d else []
        self.reads_panel.items = items
        self.empty_box.visible = not items

    def _switch(self, code, active, **event_args):
        others = [x for x in self.reads_panel.items if x["active"] and x["code"] != code]
        if active and others and not lifetime.gate("A second open link", was_free=True):
            return
        if state.call("set_second_read", code, active):
            self._load()

    def _delete(self, code, **event_args):
        if confirm("The link stops working and the readers' marks are deleted.", title="Delete this link?", buttons=[("Cancel", False), ("Delete", True)]) and state.call("delete_second_read", code):
            self._load()

    # ---- the reader
    def _note(self, head, text):
        px.set_text(self.dom_nodes["note_head"], head)
        px.set_text(self.dom_nodes["note_text"], text)
        self._part("note_part")
        window.scrollTo(0, 0)

    def _reader(self):
        n = self.dom_nodes
        r = anvil.server.call("get_second_read", self.code)
        if not r.get("ok"):
            self._note("Nothing to read here", r.get("error"))
            return
        who = r["name"] or "The person who sent you this"
        px.title("Second reader: " + r["title"])
        px.set_text(n["title"], r["title"])
        px.set_text(n["lead"], "%s wrote an answer to this case and asks for your honest marks. It takes about five minutes." % who)
        px.set_text(n["situation"], r["situation"])
        px.set_text(n["ask"], r["ask"])
        px.set_text(n["ans_head"], "Your answer" if r["mine"] else "%s answer" % (r["name"] + "\u2019s" if r["name"] else "Their"))
        px.set_text(n["answer"], r["answer"])
        self.rubric.items = r["rubric"]
        for box, size in ((self.missing_box, "1200"), (self.strong_box, "1200"), (self.reader_box, "60")):
            state.set_control_attr(box, "maxlength", size)
        self.mark_part.visible = r["mine"] or not r["full"]
        self.send_button.enabled = not r["mine"]
        self._part("read_part")
        if r["mine"]:
            px.set_text(n["lead"], "This is what your reader sees. Send them the address of this page. You can't mark it here yourself.")
        elif r["full"]:
            px.set_text(n["lead"], "This answer already has all the readers it can take. Thank you for offering.")

    @handle("send_button", "click")
    def send_button_click(self, **event_args):
        missing = (self.missing_box.text or "").strip()
        if len(missing) < 10:
            state.toast("Write one thing that is missing or unclear. It is the part that helps most.", "error")
            state.focus(self.missing_box)
            return
        self.send_button.enabled = False
        r = state.call("mark_second_read", self.code, self.rubric.value(), self.strong_box.text or "", missing, self.reader_box.text or "")
        self.send_button.enabled = True
        if r:
            self._note("Thank you. They will see your marks.", "If you lead product yourself, the Portfolio shows what your own choices would do over six quarters.")
