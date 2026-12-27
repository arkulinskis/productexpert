import anvil.server
from anvil import *

from ._anvil_designer import PracticeTemplate
from ... import px, state


class Practice(PracticeTemplate):
    """#practice: every way to practise, sorted by what you need it for. Reached from the account menu and Home; what waits
    for you comes with a word on the right (get_practice)."""

    def __init__(self, args=(), **properties):
        super().__init__(**properties)
        d = anvil.server.call("get_practice", px.today())
        due, marks, t = d["due"], d["marks"], d["teardown"]
        self.soon_panel.items = [
            {"href": "#room", "title": "Interview room", "sub": "One question at a time, and what the panel listens for."},
            {"href": "#loop", "title": "Interview Day", "sub": "Four timed rounds in a row, like the real day."},
            {"href": "#stories", "title": "Story Bank", "sub": "Your own work, ready to tell, and the questions you have no story for."},
        ] + ([{"href": "#notes", "title": "From people who hire directors", "sub": "What they told us, with their permission."}] if d["notes"] else [])
        self.where_panel.items = [
            {"href": "#check", "title": "Readiness Check", "sub": "20 calls in three minutes: your judgement."},
            {"href": "#level", "title": "Level map", "sub": "Eight questions: the size of your job beside a director\u2019s."},
        ]
        self.job_panel.items = [
            {"href": "#portfolio", "title": "The Portfolio", "sub": "Steer a team through six quarters and see what you starved."},
            {"href": "#talk/dana", "title": "Hard conversations", "sub": "Someone struggling, two rivals, a product that ends."},
            {"href": "#budget", "title": "Budget and headcount lab", "sub": "Cut 20%, then tell the team."},
            {"href": "#labs", "title": "Labs", "sub": "Experiments, metrics, retention, price and unit economics."},
        ]
        self.work_panel.items = [
            {"href": "#decisions", "title": "Decision journal", "sub": "Look back: " + due["title"] if due else "What you decided, what you expect, and what happened.", "val": "%d to look at" % due["n"] if due else "", "hot": bool(due)},
            {"href": "#studio/paste", "title": "One-pager check", "sub": "Paste your strategy and see what isn\u2019t on the page."},
            {"href": "#studio", "title": "Red Pen Studio", "sub": "Margin notes while you write a strategy or a roadmap."},
            {"href": "#second", "title": "Second Reader", "sub": "A colleague marks one of your answers.", "val": "%d new" % marks if marks else "", "hot": bool(marks)},
        ] + ([{"href": "#review", "title": "Have your case read", "sub": "A written review by the person who runs this app."}] if d["review"] else [])
        self.read_panel.items = ([{"href": "#teardown", "title": "This week\u2019s teardown", "sub": "%s: %s" % (t["company"], t["title"])}] if t else []) + [{"href": "#cases", "title": "Case files", "sub": "What other product leaders decided, and the lesson."}]
