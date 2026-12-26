from anvil import *
import anvil.js

from ._anvil_designer import StoryRowTemplate
from ... import px, storykit


class StoryRow(StoryRowTemplate):
    """A story in the bank. item = a story from get_stories plus {on}. A click raises x-open(story_id)."""

    def __init__(self, **properties):
        super().__init__(**properties)
        s, n = self.item, self.dom_nodes
        n["title"].textContent = s["title"]
        names = ", ".join(storykit.THEME[t]["name"] for t in s["themes"] if t in storykit.THEME) or "No theme yet"
        n["sub"].textContent = names + (". Told %d %s, last %s" % (s["practised"], "time" if s["practised"] == 1 else "times", px.date(s["last"], "short")) if s["practised"] else ". Not told aloud yet")
        self.row.classes["on"] = bool(s.get("on"))
        n["open"].addEventListener("click", anvil.js.report_exceptions(self._open))

    def _open(self, event):
        self.parent.raise_event("x-open", story_id=self.item["id"])
