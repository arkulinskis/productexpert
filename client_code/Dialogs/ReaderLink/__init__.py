import anvil.server
from anvil import *
from anvil.js import window

from ._anvil_designer import ReaderLinkTemplate
from ... import state


def address(code):
    return str(window.location.origin) + str(window.location.pathname) + "#second/" + code


class ReaderLink(ReaderLinkTemplate):
    """Makes a Second Reader link for one attempt. Closes with the link's code, or None."""

    def __init__(self, attempt_id="", **properties):
        super().__init__(**properties)
        self.attempt_id, self.code = attempt_id, None
        self.link_part.visible = self.error_box.visible = False

    @handle("make_button", "click")
    def make_button_click(self, **event_args):
        self.make_button.enabled = False
        r = anvil.server.call("start_second_read", self.attempt_id, bool(self.name_box.checked))
        self.make_button.enabled = True
        if not r.get("ok"):
            self.dom_nodes["error"].textContent = r.get("error") or "That didn't work."
            self.error_box.visible = True
            return
        self.code = r["item"]["code"]
        self.link_box.text = address(self.code)
        self.ask_part.visible, self.link_part.visible = False, True
        state.control(self.link_box).select()

    @handle("copy_button", "click")
    def copy_button_click(self, **event_args):
        state.copy(self.link_box.text, "Link copied")
        state.control(self.link_box).select()

    @handle("cancel_button", "click")
    def cancel_button_click(self, **event_args):
        self.raise_event("x-close-alert", value=None)

    @handle("done_button", "click")
    def done_button_click(self, **event_args):
        self.raise_event("x-close-alert", value=self.code)
