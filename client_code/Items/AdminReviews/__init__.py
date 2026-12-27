from anvil import *

from ._anvil_designer import AdminReviewsTemplate
from ... import px, state

STATUS = {"interest": "Interested", "reserved": "Paying now", "paid": "To write", "delivered": "Delivered", "refunded": "Refunded"}


class AdminReviews(AdminReviewsTemplate):
    """Admin -> Written reviews: the switch with places, price, days and refund words, and the cases (Reviews.py)."""

    def __init__(self, **properties):
        super().__init__(**properties)
        self.current: dict = {}
        self.d: dict = {}
        self.items_panel.add_event_handler("x-open", self._open)
        self._load()

    def _load(self):
        d = state.call("admin_reviews")
        if not d:
            return
        self.d = d
        s, n = d["settings"], self.dom_nodes
        for name in ("places", "price", "days"):
            getattr(self, name + "_box").text = "" if s[name] is None else str(s[name])
        self.refund_box.text = s["refund"]
        self.on_button.text = "Switch it off" if s["on"] else "Switch it on"
        px.set_text(n["state"], "On. %d of %d places taken." % (d["taken"], s["places"]) if d["live"] and d["key_set"] else
                    "On, without a price: there is no Stripe key yet, so people can only say that they are interested." if d["live"] else "Off. Nobody sees it.")
        px.set_text(n["need"], "Still to fill in: %s." % ", ".join(d["missing"]) if d["missing"] else ("Test key: no real money moves." if d["test"] else ""))
        self.items_panel.items = [{"id": x["id"], "title": x["title"] or "(the learner deleted the case)", "sub": "%s%s" % (x["email"], ", due by " + px.date(x["due"], "long") if x["status"] == "paid" else ""), "val": STATUS.get(x["status"], x["status"]), "hot": x["status"] == "paid"} for x in d["items"]]
        self.none_note.visible = not d["items"]
        self.case_part.visible = False

    def _settings(self, extra=None):
        changes = dict(extra or {})
        for name in ("places", "price", "days"):
            box = getattr(self, name + "_box").text   # a number box gives a number, an empty one None or ""
            v = "" if box is None else str(box).strip()
            if v:
                changes[name] = v
        changes["refund"] = self.refund_box.text or ""
        r = state.call("admin_review_settings", changes)
        if r:
            state.toast("Saved", "ok")
            self._load()

    @handle("save_button", "click")
    def save_button_click(self, **event_args):
        self._settings()

    @handle("on_button", "click")
    def on_button_click(self, **event_args):
        self._settings({"on": not self.d["settings"]["on"]})

    def _open(self, id, **event_args):
        x = next((i for i in self.d["items"] if i["id"] == id), None)
        if x is None:
            return
        self.current = x
        n = self.dom_nodes
        px.set_text(n["c_title"], x["title"] or "The learner deleted the case")
        px.set_text(n["c_who"], "%s, %s%s" % (x["who"] or "No name", x["email"], ", paid %s %d on %s" % (x["currency"], x["price"], px.date(x["paid_at"], "long")) if x["paid_at"] else ""))
        px.set_text(n["c_question"], x["question"])
        px.set_text(n["c_case"], x["case_text"])
        self.review_box.text = x["review"]
        can = x["status"] in ("paid", "delivered")
        self.write_box.visible, self.refund_button.visible = can, can
        self.case_part.visible = True
        n["c_title"].focus()

    @handle("deliver_button", "click")
    def deliver_button_click(self, **event_args):
        r = state.call("admin_deliver_review", self.current["id"], self.review_box.text or "")
        if r:
            state.toast("Delivered: they read it on #review", "ok")
            self._load()

    @handle("refund_button", "click")
    def refund_button_click(self, **event_args):
        if confirm("Stripe gives the whole amount back, and the place comes free.", title="Refund this review?", buttons=[("Cancel", False), ("Refund", True)]) and state.call("admin_refund_review", self.current["id"]):
            self._load()
