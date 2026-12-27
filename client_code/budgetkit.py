"""The budget and headcount lab (#budget): take 20% out of an invented product line, then explain it to the team. Pure Python
without imports, used by the browser and by server_code/BudgetLab.py, so there is one set of numbers. Money is in thousands of
dollars a year. The rules are ours, made for practice; all of them are shown to the learner (RULES).
"""

COMPANY = "Quayside sells booking software to marinas. Your product line costs $9.0 million a year and earns $13.0 million. The company missed its plan, and every line gives back 20%. Yours is $1.8 million."
BUDGET, TARGET, REVENUE = 9000, 1800, 13000
EXIT_EACH = 50        # one-off cost for each person who loses their job
GROUP, HALF = 4, 0.5  # fewer than GROUP people on new work: each gives half
SHARE_OWN, SHARE_ALL = 0.04, 0.01
MAX_MOVE = 6          # how many people a team can grow by

# id, name, what it does, people, cost of one person, people needed to keep what exists running, revenue, can it be ended
TEAMS: list = [
    {"id": "core", "name": "Booking engine", "line": "The part every marina uses, every day.", "people": 12, "cost": 150, "run": 5, "rev": 8200, "end": False},
    {"id": "pay", "name": "Payments", "line": "Deposits, invoices, refunds.", "people": 8, "cost": 160, "run": 4, "rev": 3400, "end": False},
    {"id": "guest", "name": "Guest app", "line": "Boaters book and check in by phone.", "people": 7, "cost": 145, "run": 3, "rev": 900, "end": True},
    {"id": "rep", "name": "Reports", "line": "Occupancy and income, for owners.", "people": 5, "cost": 140, "run": 2, "rev": 500, "end": True},
    {"id": "sup", "name": "Support", "line": "Phone, email, getting new marinas started.", "people": 10, "cost": 80, "run": 8, "rev": 0, "end": False},
    {"id": "plat", "name": "Reliability", "line": "Servers, security, nights and weekends.", "people": 6, "cost": 165, "run": 5, "rev": 0, "end": False},
]
# id, name, what it is, budget, step, how much can go before it hurts
SPEND: list = [
    {"id": "open", "name": "Open posts", "line": "Four people you were allowed to hire and haven't.", "max": 600, "step": 150, "slack": 600},
    {"id": "cloud", "name": "Cloud and hosting", "line": "Servers, storage, backups.", "max": 900, "step": 50, "slack": 150},
    {"id": "agency", "name": "Outside testers", "line": "They test the booking engine before each release.", "max": 480, "step": 40, "slack": 120},
    {"id": "travel", "name": "Travel and events", "line": "Visits to marinas, two trade fairs.", "max": 180, "step": 20, "slack": 100},
    {"id": "tools", "name": "Software licences", "line": "Design, analytics, project tools.", "max": 255, "step": 15, "slack": 75},
]
TEAM: dict = {t["id"]: t for t in TEAMS}
LINE: dict = {s["id"]: s for s in SPEND}
PEOPLE = 48   # in post today, before anything changes

RULES = [
    ("Saving", "What you cut, for a full year: people at their team's cost, other spending dollar for dollar."),
    ("People", "Moving someone to another team keeps their job. Anyone you neither keep nor move loses it, and each of those costs $50k once. That is the exercise's figure; the real one depends on the law, the contract and what your company chooses to do."),
    ("Keeping it running", "Every team needs a number of people for what already exists. Each person short puts 4% of that team's revenue at risk. In Support and Reliability it is 1% of all revenue, because everybody depends on them."),
    ("New work", "Who is left over does new work. With fewer than four people on it, each gives half, because the rest goes on covering for each other."),
    ("Ending a product", "The Guest app and Reports can be ended. Then nobody is needed to keep them running and all their revenue is lost."),
    ("Cloud and hosting", "The first $150k is waste. After that every $50k needs one more person in Reliability."),
    ("Outside testers", "The first $120k can go. After that every $120k is one more person's work for the Booking engine."),
    ("Travel and licences", "The first $100k of travel can go; after that each dollar saved puts two dollars of revenue at risk. The first $75k of licences can go; after that every $45k costs the new work of one person."),
    ("What it leaves out", "What the cut does to people: who leaves on their own, how much trust goes, how the rest work in the months after. No model gives you that number."),
]


def _the(name):
    """Reports, but the Guest app and the Booking engine: how the name reads inside a sentence."""
    return "the " + name if name in ("Guest app", "Booking engine") else name


def _and(names):
    return ", ".join(names[:-1]) + " and " + names[-1] if len(names) > 1 else "".join(names)


def start():
    """A plan is {"people": {team: people}, "cut": {line: thousands}, "end": [team ids]}."""
    return {"people": {t["id"]: t["people"] for t in TEAMS}, "cut": {s["id"]: 0 for s in SPEND}, "end": []}


def _whole(v):
    try:
        return int(v)
    except (TypeError, ValueError, OverflowError):
        return None


def clean(plan):
    """(plan with whole numbers inside the limits, problem or None)."""
    plan = plan if isinstance(plan, dict) else {}
    people, cut, end = plan.get("people"), plan.get("cut"), plan.get("end")
    if not isinstance(people, dict):
        people = {}
    if not isinstance(cut, dict):
        cut = {}
    if not isinstance(end, (list, tuple)):
        end = []
    out = {"people": {}, "cut": {}, "end": [t["id"] for t in TEAMS if t["end"] and t["id"] in end]}
    for t in TEAMS:
        n = _whole(people.get(t["id"], t["people"]))
        if n is None or n < 0 or n > t["people"] + MAX_MOVE:
            return None, "%s can have between 0 and %d people." % (t["name"], t["people"] + MAX_MOVE)
        if n == 0 and t["id"] not in out["end"]:
            return None, "%s has nobody left, but it isn't ended." % t["name"]
        out["people"][t["id"]] = 0 if t["id"] in out["end"] else n
    for s in SPEND:
        c = _whole(cut.get(s["id"], 0))
        if c is None or c < 0 or c > s["max"] or c % s["step"]:
            return None, "%s can be cut in steps of %s, up to %s." % (s["name"], money(s["step"]), money(s["max"]))
        out["cut"][s["id"]] = c
    if sum(out["people"].values()) > PEOPLE:
        return None, "That is more people than you have. Take them out of one team before you add them to another."
    return out, None


def need(plan, tid):
    """People a team needs to keep what exists running, after the cuts elsewhere."""
    if tid in plan["end"]:
        return 0
    n = TEAM[tid]["run"]
    if tid == "plat":
        over = max(0, plan["cut"]["cloud"] - LINE["cloud"]["slack"])
        n += -(-over // 50)
    if tid == "core":
        over = max(0, plan["cut"]["agency"] - LINE["agency"]["slack"])
        n += -(-over // 120)
    return n


def result(plan):
    """Everything the plan does, by the rules above. plan must be clean()."""
    rows, risk, lost, new_work, before_new, thin = [], 0.0, 0, 0.0, 0.0, []
    saved_people = 0
    for t in TEAMS:
        tid, n = t["id"], plan["people"][t["id"]]
        want = need(plan, tid)
        short = max(0, want - n)
        saved_people += (t["people"] - n) * t["cost"]
        at_risk = short * (SHARE_OWN * t["rev"] if t["rev"] else SHARE_ALL * REVENUE)
        risk += at_risk
        spare = 0.0
        if tid in plan["end"]:
            lost += t["rev"]
        if t["rev"]:
            free = max(0, n - want)
            spare = free * (HALF if 0 < free < GROUP else 1.0)
            if 0 < free < GROUP and tid not in plan["end"]:
                thin.append(t["name"])
            f0 = t["people"] - t["run"]
            before_new += f0 * (HALF if 0 < f0 < GROUP else 1.0)
        new_work += spare
        rows.append({"id": tid, "name": t["name"], "line": t["line"], "before": t["people"], "now": n, "need": want, "short": short, "risk": at_risk, "ended": tid in plan["end"], "new": spare})
    cut = plan["cut"]
    risk += 2.0 * max(0, cut["travel"] - LINE["travel"]["slack"])
    new_work -= max(0, cut["tools"] - LINE["tools"]["slack"]) / 45.0
    new_work = max(0.0, new_work)
    open_left = 4 - cut["open"] // 150
    saved_spend = sum(cut.values())
    total = sum(plan["people"].values())
    jobs = PEOPLE - total
    moved = sum(max(0, plan["people"][t["id"]] - t["people"]) for t in TEAMS)
    saving = saved_people + saved_spend
    return {"rows": rows, "saving": saving, "left": TARGET - saving, "from_people": saved_people, "from_spend": saved_spend, "jobs": jobs, "moved": moved, "exit": jobs * EXIT_EACH,
            "first_year": saving - jobs * EXIT_EACH, "risk": int(round(risk)), "lost": lost, "new": round(new_work, 1), "new_before": round(before_new, 1), "open": open_left,
            "thin": thin, "cost_after": BUDGET - saving, "ended": [TEAM[i]["name"] for i in plan["end"]]}


def money(k):
    """Thousands of dollars -> '$150k' or '$1.85m'."""
    k = int(round(k))
    if not k:
        return "$0"
    if abs(k) < 1000:
        return "%s$%dk" % ("-" if k < 0 else "", abs(k))
    return "%s$%sm" % ("-" if k < 0 else "", ("%.3f" % (abs(k) / 1000.0)).rstrip("0").rstrip("."))


def _plan(people, cut, end=()):
    p = start()
    p["people"].update(people)
    p["cut"].update(cut)
    p["end"] = list(end)
    for i in end:
        p["people"][i] = 0
    return p


# Three ways most companies do it, played by the same rules. All three save at least the target.
PLANS = [
    {"id": "even", "name": "A bit from everyone", "line": "Every team and every budget gives about the same share.",
     "plan": _plan({"core": 10, "pay": 6, "guest": 6, "rep": 4, "sup": 8, "plat": 5}, {"open": 150, "cloud": 200, "agency": 120, "travel": 40, "tools": 60})},
    {"id": "guest", "name": "End the Guest app", "line": "One product ends and its people go. The rest gives up open posts and waste.",
     "plan": _plan({}, {"open": 450, "cloud": 150, "agency": 120, "travel": 40, "tools": 30}, ("guest",))},
    {"id": "move", "name": "End Reports, keep its people", "line": "Reports ends and four of its five people move to the Booking engine and Payments. The money comes from open posts, other spending and people elsewhere.",
     "plan": _plan({"core": 15, "pay": 9, "guest": 4, "sup": 8, "plat": 5}, {"open": 600, "cloud": 150, "agency": 120, "travel": 100, "tools": 75}, ("rep",))},
]


def says(r):
    """What the plan does, in sentences: [{text, tone good|bad|mixed}]. The same tones as the Portfolio's lines."""
    out = []
    if r["left"] > 0:
        out.append({"text": "You are %s short of what was asked." % money(r["left"]), "tone": "bad"})
    else:
        out.append({"text": "You found %s, which is %s." % (money(r["saving"]), "exactly what was asked" if not r["left"] else money(-r["left"]) + " more than asked"), "tone": "good" if r["left"] > -150 else "mixed"})
    if r["jobs"]:
        out.append({"text": "%s. That costs %s once, so the first year saves %s." % ("One person loses their job" if r["jobs"] == 1 else "%d people lose their jobs" % r["jobs"], money(r["exit"]), money(r["first_year"])), "tone": "bad"})
    else:
        out.append({"text": "Nobody loses their job.", "tone": "good"})
    if r["moved"]:
        out.append({"text": "%s to another team and keep%s their job." % ("One person moves" if r["moved"] == 1 else "%d people move" % r["moved"], "s" if r["moved"] == 1 else ""), "tone": "mixed"})
    for x in r["rows"]:
        if x["short"]:
            out.append({"text": "%s needs %d people to keep going and has %d. That puts %s of revenue a year at risk." % (("The " if x["id"] == "core" else "") + x["name"], x["need"], x["now"], money(x["risk"])), "tone": "bad"})
    for name in r["ended"]:
        t = [x for x in TEAMS if x["name"] == name][0]
        out.append({"text": "%s ends. %s a year goes with it, and its customers have to be told." % ("The Guest app" if t["id"] == "guest" else name, money(t["rev"])), "tone": "mixed"})
    if r["thin"]:
        out.append({"text": "Fewer than four people are left for new work in %s. They give about half." % _and([_the(x) for x in r["thin"]]), "tone": "mixed"})
    return out


MESSAGE_RULES = [
    {"kind": "length", "low": 80, "high": 320, "yes": "{hit} words: enough, and not a letter.", "no": "{hit} words. Between 80 and 320: what happens, why, and what comes next."},
    {"kind": "digit", "yes": "There is a number in it.", "no": "No number. People will ask how many before they hear anything else."},
    {"kind": "any", "words": ("lose", "loses", "losing", "job", "jobs", "post", "posts", "nobody"), "yes": "It says what happens to people's jobs.", "no": "It doesn't say whether anyone loses their job. That is the question everybody has."},
    {"kind": "any", "words": ("stop", "stops", "end", "ends", "ending", "no longer", "won't", "not do", "stopping"), "yes": "It says what will no longer be done.", "no": "What stops? With fewer people and the same list, they'll read it as \u201cwork harder\u201d."},
    {"kind": "any", "words": ("because", "reason", "why", "missed"), "yes": "It gives the reason.", "no": "No reason. Say it plainly, also if it isn't flattering."},
    {"kind": "date", "yes": "There is a day in it.", "no": "No day. When does each person know what it means for them?"},
    {"kind": "any", "words": ("i decided", "my decision", "i chose", "i have decided", "i've decided", "decision was mine", "i made"), "yes": "It says that you decided.", "no": "Nobody seems to have decided it. You did: say so."},
    {"kind": "avoid", "words": ("exciting", "excited", "journey", "opportunity", "opportunities", "family", "rightsizing", "right-sizing", "streamline", "streamlining", "synergies", "headwinds", "lean", "leaner", "fat", "dead wood", "resources"),
     "yes": "It uses plain words, and speaks of people as people.", "no": "Words people see through, or that hurt: {hit}."},
]
MODEL = ("The company missed its plan, and our product line has to cost $1.8 million less a year. I decided how, and I want you to hear it from me. We are ending Reports on 31 March. Four of the people who build it move "
         "to the Booking engine and to Payments on 1 April. Four open posts won't be filled. Seven people lose their jobs: three in the Guest app, two in Support, one in Reports and one in Reliability. I spoke to each of them this "
         "morning, before writing this. I chose to stop one product because a little less of everything would have left every team too small to finish anything. It isn't free: we lose the owners who came for Reports, and the Guest "
         "app will only be kept running. If something on your list needs a person we no longer have, it stops too: tell me, and I'll tell whoever asked for it. I'm in the big room today from two until six, and on Thursday at ten for all of us.")
QUESTION = "Your team reads it at ten tomorrow. Write what they read."
CARE = "Here a post is a number. At work it is someone with rent to pay, and they are the first to know, not the last. Before anybody hears a figure, HR and someone who knows employment law where your people live have to have seen the plan: many countries have rules about who is told, when, and how people are chosen."
