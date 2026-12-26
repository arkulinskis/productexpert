import anvil.server
from anvil import *
from anvil.js import window

from ._anvil_designer import LandingTemplate
from ... import pfmodel as P
from ... import px, router, state

SAMPLE = {"holder": "Priya Raman", "credential": "Certificate in Discovery & Evidence", "code": "PXP-DSC-2026-T4WX9N",
          "track": "dsc", "demo": True,
          "modules": ["Continuous discovery and interviewing", "Assumption testing and evidence strength",
                      "Experimentation without fooling yourself", "Product-market fit, measured honestly"]}
# the hero's example: in this world two of the three bets would work (labelled as an example on the page)
DEMO_TRUTH = {"selfserve": True, "assist": False, "market": True}
SHOWN_CASES = ["sonos", "superhuman", "unity"]


# The app's video on the Addanapp YouTube channel (APP_MAKER/youtube/manifest.json), shown in the Watch section.
YT_VIDEO = "XmS1odUQkBs"
# The step-by-step how-to video (APP_MAKER/youtube/watch_both.py), the second frame in the Watch section.
YT_HOWTO = "MfBYmaU6x-g"


class Landing(LandingTemplate):
    """#landing (Persuade): the front door. The hero is the invoicing company from the
    Portfolio in 3D: pick one of three simple plans and play it quarter by quarter (pfmodel, in the browser). Below: the
    ways to practise, the roadmap vs outcome tree board (Components/BetBoard), then the senior PM vs director contrasts as a table, how learning works, the programs (get_catalog),
    the labs (get_labs), three case files, the sample certificate with a credential lookup, the Honour Roll
    (get_honour_roll) and questions. Static copy lives in the template."""

    def __init__(self, args=(), **properties):
        super().__init__(**properties)
        self.dom_nodes["yt_cover"].addEventListener("click", self._play)
        self.dom_nodes["yt_cover_howto"].addEventListener("click", self._play_howto)
        self.plan, self.quarter = "rule", 3
        self._steer()
        me = state.me()
        self.guest_cta.visible, self.member_cta.visible = not me, bool(me)
        self.band_guest.visible, self.band_member.visible = not me, bool(me)
        self.sample_cert.cert = dict(SAMPLE, issued=str(window.Date().toISOString()))
        state.set_control_attr(self.code_box, "aria-label", "Credential ID")
        cat = state.call("get_catalog")
        if cat:
            self.programs_panel.items = cat["tracks"]
            n = self.dom_nodes
            n["n_tracks"].textContent = str(len(cat["tracks"]))
            n["n_modules"].textContent = str(cat["totals"]["modules"])
            n["n_cases"].textContent = str(cat["cases"])
            n["n_items"].textContent = str(cat["totals"]["items"])
        self.labs_panel.items = anvil.server.call_s("get_labs")["labs"]
        cases = anvil.server.call_s("get_cases")
        self.cases_panel.items = [c for c in cases["cases"] if c["id"] in SHOWN_CASES]
        honour = anvil.server.call_s("get_honour_roll")["items"][:6]
        self.honour_panel.items = honour
        self.no_honour.visible = not honour
        self.honour_panel.visible = bool(honour)

    def _steer(self):
        """Draw the hero's example: the chosen plan after the chosen number of quarters, computed by pfmodel."""
        n, total = self.dom_nodes, P.SCN["invoice"]["quarters"]
        run = P.auto_run("invoice", DEMO_TRUTH, self.plan, self.quarter) if self.quarter else {"scn": "invoice", "truth": DEMO_TRUTH, "log": []}
        v = P.view(run)
        self.scene.show_view(v)
        for key in P.PLANS:
            state.set_control_attr(getattr(self, "plan_" + key), "aria-pressed", "true" if key == self.plan else "false")
        px.set_text(n["st_q"], "%d of %d" % (self.quarter, total))
        px.set_text(n["st_rate"], P.money(v["rate"]))
        px.set_text(n["st_debt"], P.num(v["debt"]))
        if not self.quarter:
            say = "32 people, five places to put them, and three bets nobody has tested yet."
        elif self.quarter < total:
            say = " ".join([x["text"].replace("You said no", "This plan said no") for x in v["history"][-1]["notes"]][-2:])
        else:
            say = "The run and the year after it bring in %s. Now try to beat that with your own plan." % P.money(P.replay(run)["value"])
        px.set_text(n["st_say"], say)
        self.next_button.text = "Play the next quarter" if self.quarter < total else "Start again"

    def _choose(self, plan):
        self.plan = plan
        self._steer()

    @handle("plan_held", "click")
    def plan_held_click(self, **event_args):
        self._choose("held")

    @handle("plan_even", "click")
    def plan_even_click(self, **event_args):
        self._choose("even")

    @handle("plan_rule", "click")
    def plan_rule_click(self, **event_args):
        self._choose("rule")

    @handle("next_button", "click")
    def next_button_click(self, **event_args):
        self.quarter = self.quarter + 1 if self.quarter < P.SCN["invoice"]["quarters"] else 0
        self._steer()

    def _play(self, event):
        """Swap the video's cover for YouTube's player (privacy-enhanced); nothing loads from YouTube before this click."""
        self.dom_nodes["yt_frame"].innerHTML = (
            '<iframe src="https://www.youtube-nocookie.com/embed/' + YT_VIDEO + '?autoplay=1&rel=0&playsinline=1" '
            'title="Product Expert video" allow="autoplay; encrypted-media; picture-in-picture; fullscreen" allowfullscreen '
            'referrerpolicy="strict-origin-when-cross-origin"></iframe>')

    def _play_howto(self, event):
        """Swap the how-to video's cover for YouTube's player (privacy-enhanced); nothing loads from YouTube before this click."""
        self.dom_nodes["yt_frame_howto"].innerHTML = (
            '<iframe src="https://www.youtube-nocookie.com/embed/' + YT_HOWTO + '?autoplay=1&rel=0&playsinline=1" '
            'title="Product Expert how-to video" allow="autoplay; encrypted-media; picture-in-picture; fullscreen" allowfullscreen '
            'referrerpolicy="strict-origin-when-cross-origin"></iframe>')
    @handle("code_box", "pressed_enter")
    def code_box_pressed_enter(self, **event_args):
        self.verify_button_click()

    @handle("verify_button", "click")
    def verify_button_click(self, **event_args):
        code = (self.code_box.text or "").strip()
        if code:
            router.go("verify", code.upper())
