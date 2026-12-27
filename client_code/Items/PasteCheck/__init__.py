import anvil.media
from anvil import *

from ._anvil_designer import PasteCheckTemplate
from ... import pastekit as K
from ... import px, state

KEY = "paste_onepager"


class PasteCheck(PasteCheckTemplate):
    """#studio/paste: paste a whole strategy and see which of ten things are on the page, each found by a rule that is shown
    (pastekit.read). It runs on this device; nothing is kept, here or with us, until the reader presses a button."""

    def __init__(self, doc=None, **properties):
        super().__init__(**properties)
        self.doc_id, self.result = None, None
        state.set_control_attr(self.text_box, "maxlength", str(K.MAX_TEXT))
        kept = state.store_get(KEY)
        if doc:
            self.doc_id, self.title_box.text, self.text_box.text = doc["id"], doc["title"], doc["doc"]["text"]
        elif kept:
            self.title_box.text, self.text_box.text = str(kept["title"]), str(kept["text"])
        self.result_part.visible = False
        self.save_button.visible = bool(state.me())
        self.forget_button.visible = bool(kept) and not doc
        if self.text_box.text:
            self._read()

    @handle("read_button", "click")
    def read_button_click(self, **event_args):
        if len((self.text_box.text or "").split()) < 20:
            state.toast("Paste the whole text first: at least a few sentences.", "error")
            return
        self._read()
        n = self.dom_nodes
        n["head"].scrollIntoView(px.js({"block": "center", "behavior": "auto"}))
        n["head"].focus()

    def _read(self):
        r = self.result = K.read(self.text_box.text or "")
        n = self.dom_nodes
        px.set_text(n["head"], "%d of %d are on the page" % (r["found"], len(r["items"])))
        self.items_panel.items = [x for x in r["items"] if not x["found"]] + [x for x in r["items"] if x["found"]]
        self.remarks_panel.items = [{"text": t, "tone": "mixed"} for t in r["remarks"]]
        self.result_part.visible = True

    @handle("keep_button", "click")
    def keep_button_click(self, **event_args):
        state.store_set(KEY, px.js({"title": self.title_box.text or "", "text": self.text_box.text or ""}))
        self.forget_button.visible = True
        state.toast("Kept in this browser only", "ok")

    @handle("forget_button", "click")
    def forget_button_click(self, **event_args):
        state.store_set(KEY, None)
        self.forget_button.visible = False
        state.toast("Forgotten. It is on the screen until you leave.", "ok")

    @handle("save_button", "click")
    def save_button_click(self, **event_args):
        r = state.call("save_paste", self.doc_id, self.title_box.text or "", self.text_box.text or "")
        if r:
            self.doc_id = r["doc"]["id"]
            state.toast("Saved to your account. You find it under Red Pen Studio, and can delete it there.", "ok")

    @handle("copy_button", "click")
    def copy_button_click(self, **event_args):
        self._read()
        state.copy(K.markdown(self.title_box.text or "", self.text_box.text or "", self.result), "Copied with the notes")

    @handle("file_button", "click")
    def file_button_click(self, **event_args):
        self._read()
        anvil.media.download(BlobMedia("text/markdown", K.markdown(self.title_box.text or "", self.text_box.text or "", self.result).encode("utf-8"), name="strategy-check.md"))
