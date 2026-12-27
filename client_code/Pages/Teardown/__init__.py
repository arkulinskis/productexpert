import anvil.server
from anvil import *

from ._anvil_designer import TeardownTemplate
from ... import px, state

REASONS = [("It is rude, or attacks a person", "rude"), ("It gives away something private", "private"), ("It states something false as a fact", "wrong"), ("It is an advert", "advert")]


class Teardown(TeardownTemplate):
    """#teardown (this week's) and #teardown/<id>: a public product decision, told from its sources, what it gave and cost, and
    a question. Members comment under the name they typed; guests see how many comments there are."""

    def __init__(self, args=(), **properties):
        super().__init__(**properties)
        self.id = args[0] if args else None
        self.comments_panel.add_event_handler("x-delete", self._delete)
        self.comments_panel.add_event_handler("x-report", self._report)
        state.set_control_attr(self.comment_box, "maxlength", "1200")
        self._load()

    def _load(self):
        r = anvil.server.call("get_teardown", self.id)
        n = self.dom_nodes
        self.body_part.visible, self.missing_part.visible = bool(r.get("ok")), not r.get("ok")
        if not r.get("ok"):
            px.set_text(n["title"], "No such teardown")
            return
        t = r["teardown"]
        self.tid = t["id"]
        px.title("%s: %s" % (t["company"], t["title"]))
        px.set_text(n["title"], t["title"])
        px.set_text(n["where"], "%s%s, %s" % ("This week: " if r["now"] else "", t["company"], t["when"]))
        self.what_panel.items = t["what"]
        px.set_text(n["gain"], t["gain"])
        px.set_text(n["cost"], t["cost"])
        self.look_panel.items = [{"text": x, "tone": ""} for x in t["look"]]
        px.set_text(n["ask"], t["ask"])
        self.sources_panel.items = [{"label": s[0], "url": s[1]} for s in t["sources"]]
        px.set_text(n["checked"], "Opened on %s. What it gave and what it cost is our reading, for teaching; the company may see it differently." % px.date(t["checked"], "long"))
        n["mod"].setAttribute("href", "#module/" + t["module"]["id"])
        px.set_text(n["mod"], t["module"]["title"])
        self.others_panel.items = [{"href": "#teardown/" + o["id"], "title": "%s: %s" % (o["company"], o["title"]), "sub": o["line"]} for o in r["others"]]
        self.others_box.visible = bool(r["others"])
        me = r["signed_in"]
        self.write_box.visible, self.guest_box.visible = me, not me
        px.set_text(n["count"], state.plural(r["count"], "comment") if r["count"] else "No comments yet")
        px.set_text(n["guest"], "Members have written %s. Sign in to read them and to answer." % state.plural(r["count"], "comment") if r["count"] else "Nobody has answered yet. Sign in to be the first.")
        px.set_text(n["as"], "Shown to members as \u201c%s\u201d. You can change the name in your profile. No links." % r["name"])
        self.comments_panel.items = r["comments"]

    @handle("send_button", "click")
    def send_button_click(self, **event_args):
        self.send_button.enabled = False
        r = state.call("add_comment", self.tid, self.comment_box.text or "", px.today())
        self.send_button.enabled = True
        if r:
            self.comment_box.text = ""
            self._load()

    def _delete(self, id, **event_args):
        if confirm("It is gone for good.", title="Delete your comment?", buttons=[("Cancel", False), ("Delete", True)]) and state.call("delete_comment", id):
            self._load()

    def _report(self, id, **event_args):
        box = DropDown(items=REASONS, include_placeholder=True, placeholder="What is wrong with it?")
        if alert(box, title="Report this comment", buttons=[("Cancel", False), ("Report", True)]) and box.selected_value:
            r = state.call("report_comment", id, box.selected_value)
            if r:
                state.toast("You have reported it before." if r["already"] else "Thank you. Hidden until we have looked at it." if r["hidden"] else "Thank you. We'll look at it.", "ok")
                self._load()
