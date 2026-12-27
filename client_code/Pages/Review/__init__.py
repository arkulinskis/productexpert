import anvil.server
from anvil import *
from anvil.js import window

from ._anvil_designer import ReviewTemplate
from ... import px, router, state

STATUS = {"draft": "Not sent yet", "interest": "Noted", "reserved": "Waiting for payment", "paid": "Being reviewed", "delivered": "Your review is here", "refunded": "Refunded"}


def _money(d):
    return "$%d" % d["price"] if d["currency"] == "USD" else "%s %d" % (d["currency"], d["price"])


class Review(ReviewTemplate):
    """#review: a written review of your own case by the person who runs the app. Hidden until the admin opens it; without a
    Stripe key it only takes a note of interest and names no price. #review/paid/<session> = back from Stripe, which is asked
    again here (Reviews.py). A case is seen by its author and the admin only."""

    def __init__(self, args=(), **properties):
        super().__init__(**properties)
        self.current: dict = {}
        self.d: dict = {}
        self.items_panel.add_event_handler("x-open", self._open)
        for name, cap in (("title", 140), ("question", 600), ("case", 15000)):
            state.set_control_attr(getattr(self, name + "_box"), "maxlength", str(cap))
        if len(args) > 1 and args[0] == "paid" and state.me():
            r = state.call("review_confirm", args[1])
            if r:
                state.toast("Paid. Your review is due by %s." % px.date(r["item"]["due"], "long"), "ok")
            router.replace("review")
        self._load()

    def _part(self, name):
        for p in ("offer_part", "edit_part", "read_part", "closed_part"):
            getattr(self, p).visible = p == name
        window.scrollTo(0, 0)

    def _load(self):
        d = anvil.server.call("get_review")
        self.d = d
        items, n = d["items"], self.dom_nodes
        if not d["on"] and not items:
            self._part("closed_part")
            return
        self.offer_box.visible = d["on"]
        me = d["signed_in"]
        if d["on"]:
            pay = d["pay"]
            px.set_text(n["price"], _money(d) if pay else "Not open yet")
            px.set_text(n["left"], "%d of %d places free" % (d["left"], d["places"]) if pay else "We are finding out whether people want this")
            px.set_text(n["days"], "Written within %d days of paying. You read it here on this page." % d["days"] if pay else "Send your case, and we note that you want this. There is nothing to pay.")
            px.set_text(n["refund"], d["refund"] if pay else "")
            n["refund_row"].hidden, n["test"].hidden = not pay, not (pay and d["test"])
        self.new_button.visible = bool(d["on"] and me)
        self.new_button.text = "Write your case" if d.get("pay") else "I would want this"
        self.guest_line.visible = bool(d["on"] and not me)
        self.items_box.visible = bool(items)
        self.items_panel.items = [{"id": x["id"], "title": x["title"] or "A case you deleted", "sub": "Due by %s" % px.date(x["due"], "long") if x["status"] == "paid" else px.date(x["delivered"] or x["created"], "long"), "val": STATUS.get(x["status"], ""), "hot": x["status"] in ("reserved", "delivered")} for x in items]
        self._part("offer_part")

    @handle("new_button", "click")
    def new_button_click(self, **event_args):
        self._edit(None)

    def _open(self, id, **event_args):
        x = next((i for i in self.d["items"] if i["id"] == id), None)
        if x is None:
            return
        if x["status"] in ("draft", "interest") and self.d["on"]:
            self._edit(x)
        else:
            self._read(x)

    def _edit(self, x):
        self.current = x or {}
        self.title_box.text, self.question_box.text, self.case_box.text = (x["title"], x["question"], x["case_text"]) if x else ("", "", "")
        pay = self.d.get("pay")
        self.pay_button.visible = bool(pay)
        full = bool(pay and self.d["left"] < 1)
        self.pay_button.enabled = not full
        self.pay_button.text = "All places are taken" if full else "Save and pay " + _money(self.d) if pay else ""
        self.save_button.text = "Save for later" if pay else "Send"
        self.save_button.role = ["btn"] if pay else ["btn", "btn-primary"]
        self.drop_button.visible = x is not None
        self._part("edit_part")
        state.focus(self.title_box)

    def _save(self):
        r = state.call("save_review_case", self.current["id"] if self.current else None, self.title_box.text or "", self.question_box.text or "", self.case_box.text or "")
        if r:
            self.current = r["item"]
        return r

    @handle("save_button", "click")
    def save_button_click(self, **event_args):
        if self._save():
            state.toast("Saved" if self.d.get("pay") else "Thank you, noted. If this opens, you see it here.", "ok")
            self._load()

    @handle("pay_button", "click")
    def pay_button_click(self, **event_args):
        self.pay_button.enabled = False
        r = state.call("review_checkout", self.current["id"]) if self._save() else None
        if r:
            window.location.href = r["url"]
            return
        self.pay_button.enabled = True

    def _read(self, x):
        self.current = x
        n = self.dom_nodes
        px.set_text(n["r_title"], x["title"] or "A case you deleted")
        px.set_text(n["r_status"], STATUS.get(x["status"], "") + (". Due by %s." % px.date(x["due"], "long") if x["status"] == "paid" else "."))
        px.set_text(n["r_question"], x["question"])
        px.set_text(n["r_case"], x["case_text"])
        px.set_text(n["r_review"], x["review"])
        n["r_review_box"].hidden = not x["review"]
        self.go_pay_button.visible = x["status"] == "reserved"
        self.erase_button.visible = x["status"] != "reserved" and bool(x["case_text"] or x["review"])
        self._part("read_part")

    @handle("go_pay_button", "click")
    def go_pay_button_click(self, **event_args):
        r = state.call("review_checkout", self.current["id"])
        if r:
            window.location.href = r["url"]
        else:
            self._load()

    @handle("back_button", "click")
    @handle("read_back_button", "click")
    def back_button_click(self, **event_args):
        x = self.current
        if self.edit_part.visible and (self.case_box.text or "").strip() != (x.get("case_text") or "") and not confirm("What you wrote here isn't saved.", title="Leave without saving?", buttons=[("Stay", False), ("Leave", True)]):
            return
        self._load()

    @handle("drop_button", "click")
    @handle("erase_button", "click")
    def erase_button_click(self, **event_args):
        paid = self.current["status"] in ("paid", "delivered", "refunded")
        text = "The case and the review are gone for good. Only the payment itself stays on record." if paid else "It is gone for good."
        if self.current["status"] == "paid":
            text = "Your review isn't written yet, and without the case it can't be. Ask for your money back first. " + text
        if confirm(text, title="Delete this case?", buttons=[("Cancel", False), ("Delete", True)]) and state.call("delete_review_case", self.current["id"]):
            self._load()
