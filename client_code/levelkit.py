"""The level gap map (#level): eight sides of the job, four steps on each, and the three modules to do first. Pure Python
without imports, used by the browser (guests: nothing is sent) and by server_code/Levels.py. The steps are ours. What a director
answers for was checked against one company's public description (SOURCE); titles mean different things in different places.
"""

SOURCE = {"label": "GitLab handbook: Product Management Leadership (Group Manager to Senior Director)",
          "url": "https://handbook.gitlab.com/job-description-library/product/product-management-leadership/", "checked": "27 December 2026"}
TOP = 3
# id, name, the question, four answers from narrow to a director's, modules for it (in order), programs it belongs to
SIDES: list = [
    {"id": "scope", "name": "What you answer for", "ask": "If it goes wrong, what lands on your desk?", "modules": ["str-portfolio", "core-judgement"], "tracks": ["str", "core"],
     "steps": ["A feature, or one part of a product", "One product or area, with one team", "Several teams whose work has to fit together", "A whole product line, and what it does for the business"]},
    {"id": "horizon", "name": "How far ahead", "ask": "How far ahead do your decisions reach?", "modules": ["str-kernel", "str-dynamics"], "tracks": ["str"],
     "steps": ["This sprint or this month", "This quarter", "This year", "Two years, and I have written down why"]},
    {"id": "people", "name": "People", "ask": "What do you do for the people who build it?", "modules": ["org-talent", "org-coaching"], "tracks": ["org"],
     "steps": ["I work with them, and somebody else leads them", "I coach one or two people, without the formal part", "I hire, review and grow product managers", "I lead people who lead others, and decide who gets which job"]},
    {"id": "money", "name": "Money", "ask": "Whose money do you decide about?", "modules": ["biz-economics", "com-board"], "tracks": ["biz", "com"],
     "steps": ["None that I know of", "I make the case, and others decide", "I have a budget and explain where it went", "I answer for revenue and cost, and move people between bets"]},
    {"id": "stop", "name": "Stopping work", "ask": "What was the last thing you ended?", "modules": ["core-decisions", "str-portfolio"], "tracks": ["core", "str"],
     "steps": ["A ticket, or a small feature", "A project of my own team", "Something another team wanted to continue", "A product or a programme, and I told the people myself"]},
    {"id": "execs", "name": "The top table", "ask": "What happens when an executive disagrees with you?", "modules": ["inf-exec", "inf-stakeholders"], "tracks": ["inf"],
     "steps": ["My manager handles it", "I prepare the material, and somebody else presents it", "I argue it myself, and sometimes win", "They ask me before they decide, and I have changed a decision there"]},
    {"id": "evidence", "name": "Evidence", "ask": "Who decides what counts as proof?", "modules": ["dsc-experiments", "grw-northstar"], "tracks": ["dsc", "grw"],
     "steps": ["I use the numbers I'm given", "I set the measure for my own work", "I check the evidence other teams bring", "I set the bar for everyone, before the test starts"]},
    {"id": "system", "name": "How work gets decided", "ask": "Who set up the way your teams plan and decide?", "modules": ["org-cadence", "org-design"], "tracks": ["org"],
     "steps": ["It was there when I came", "I run the planning for my team", "I changed how several teams plan together", "I designed it: who decides what, how often, and what happens when it's late"]},
]
SIDE: dict = {s["id"]: s for s in SIDES}

HOW = [
    "Each answer is a step from 1 to 4. Step 4 is what we describe as a director's scope. The gap is the number of steps in between.",
    "The widest gap comes first. If two are equally wide, one where you missed a statement in your last Readiness Check goes first; after that, the order on this page.",
    "Each side of the job has two modules. We go down the list and take the first one you haven't completed, then start again at the top, until there are three.",
    "It compares what you say about your work with a description. It can't see your work, and it doesn't say whether somebody will hire you.",
]


def clean(answers):
    """{side: 0-3} for the sides that have a valid answer."""
    out = {}
    if isinstance(answers, dict):
        for s in SIDES:
            v = answers.get(s["id"])
            if isinstance(v, (int, float)) and not isinstance(v, bool) and v in (0, 1, 2, 3):
                out[s["id"]] = int(v)
    return out


def gaps(answers, missed_tracks=()):
    """The eight sides, widest gap first: [{id, name, yours, director, step, gap, missed}]."""
    rows = []
    for i, s in enumerate(SIDES):
        v = answers.get(s["id"], 0)
        rows.append({"id": s["id"], "name": s["name"], "step": v, "gap": TOP - v, "yours": s["steps"][v], "director": s["steps"][TOP], "missed": any(t in missed_tracks for t in s["tracks"]), "order": i})
    return sorted(rows, key=lambda r: (-r["gap"], 0 if r["missed"] else 1, r["order"]))


def first_three(answers, done=(), missed_tracks=()):
    """[{module, side, gap}]: the three modules to do first. Sides without a gap come last, so there are always three while modules are left."""
    rows = gaps(answers, missed_tracks)
    picked, out = [], []
    for turn in range(2):
        for r in rows:
            left = [m for m in SIDE[r["id"]]["modules"] if m not in done and m not in picked]
            taken = len([p for p in out if p["side"] == r["id"]])
            if left and taken <= turn and len(out) < 3:
                picked.append(left[0])
                out.append({"module": left[0], "side": r["id"], "name": r["name"], "gap": r["gap"]})
    return out


def summary(answers):
    there = len([v for v in answers.values() if v == TOP])
    near = len([v for v in answers.values() if v == TOP - 1])
    return {"there": there, "near": near, "far": len(SIDES) - there - near}
