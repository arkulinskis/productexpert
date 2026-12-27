import anvil.server
from anvil import *

from ._anvil_designer import NotesTemplate


class Notes(NotesTemplate):
    """#notes: what people who hire product directors told us, each shown with their permission. Nothing links here until the
    admin has published one (Admin -> Hiring managers)."""

    def __init__(self, args=(), **properties):
        super().__init__(**properties)
        items = anvil.server.call("get_manager_notes")["items"]
        self.notes_panel.items = items
        self.empty_part.visible = not items
