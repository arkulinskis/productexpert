"""Paste a whole strategy, see what isn't on the page (#studio/paste). Pure Python; it runs on the reader's own device. Ten
things a one-page strategy usually has, each found by a rule that is shown next to it (words, numbers, dates). It says "there is
a sentence that looks like this" or "I found none". It can't tell whether the strategy is any good, and says so. No AI.
"""
from . import redpen

MAX_TEXT = 12000
ONE_PAGE = 700   # words

# id, what should be there, the question to answer when it is missing, the rule in words, source key in redpen.SRC, module
LIST: list = [
    {"id": "problem", "name": "The problem", "gap": "What is hard right now, in one sentence, without your solution in it?", "rule": "a sentence with a word such as problem, losing, slow, fell, risk, too many", "src": "rumelt", "module": "str-kernel"},
    {"id": "evidence", "name": "Evidence for it", "gap": "Which number, or what customers said, shows that the problem is real today?", "rule": "a sentence with a number that isn't a goal or a date, or with interviews, survey, data", "src": "rumelt", "module": "dsc-assumptions"},
    {"id": "who", "name": "Which customers", "gap": "Which customers is this for, and which not?", "rule": "a sentence that names a kind of customer: small, large, new, segment, teams, firms, buyers", "src": "martin", "module": "biz-positioning"},
    {"id": "choice", "name": "The choice", "gap": "What is the approach? A sensible competitor should be able to choose the opposite.", "rule": "a sentence with instead of, rather than, focus on, we only, comes first, choose, bet on, and not merely a goal", "src": "martin", "module": "str-kernel"},
    {"id": "no", "name": "What you will not do", "gap": "Name two reasonable things people will expect and won't get.", "rule": "a sentence with we won't, we will not, we don't, no longer, we stop, not now, out of scope", "src": "porter", "module": "str-portfolio"},
    {"id": "steps", "name": "Two to seven steps", "gap": "What happens first, second and third? More than seven is a to-do list.", "rule": "two to seven lines that start with a dash, a dot or a number, or sentences with we will", "src": "rumelt", "module": "str-kernel"},
    {"id": "owner", "name": "Who does it", "gap": "Whose names or teams stand behind the steps?", "rule": "a sentence with owns, owner, leads, led by, responsible, or a team doing something", "src": None, "module": "org-cadence"},
    {"id": "measure", "name": "How you'll know", "gap": "What changes for customers or the business if it works? Not what you ship.", "rule": "a sentence with a result (retention, renewals, revenue, usage, time saved) and a number, or with measure or know", "src": "outcomes", "module": "grw-northstar"},
    {"id": "when", "name": "By when", "gap": "When do you look again? One date is enough.", "rule": "a month, a quarter, a year or a date", "src": None, "module": "org-cadence"},
    {"id": "wrong", "name": "What would change your mind", "gap": "What would you have to see to stop, or to do something else?", "rule": "a sentence with if, unless, risk, assume, wrong, revisit, change course", "src": "rumelt", "module": "core-decisions"},
]
PROBLEM = ("problem", "problems", "challenge", "losing", "lose", "lost", "slow", "slower", "slowed", "fell", "falling", "drop", "dropped", "declining", "decline", "shrinking", "risk", "threat", "struggle", "struggling", "stuck", "hard",
           "expensive", "churn", "leave", "leaving", "complain", "complaints", "too many", "too few", "too long", "because", "fail", "fails", "failing", "behind", "cannot", "can't")
GOALISH = ("goal", "target", "aim", "grow to", "reach", "increase", "double", "triple", "by 20", "will be", "become")
PROOF = ("interviews", "interviewed", "survey", "surveyed", "data", "evidence", "customers said", "customers told", "support tickets", "calls with")
WHO = ("small", "large", "mid", "midsize", "enterprise", "segment", "segments", "new customers", "existing customers", "buyers", "firms", "clinics", "agencies", "schools", "owners", "freelancers", "startups", "families", "businesses", "companies", "teams with",
       "customers who", "users who", "people who", "companies with", "teams who", "customers with")
CHOICE = ("instead of", "rather than", "focus on", "focused on", "concentrate", "we only", "only for", "we first", "comes first", "come first", "before we", "before anything", "choose", "chose", "bet on", "prioritise", "prioritize", "win by", "double down")
WONT = ("we won't", "we will not", "we wont", "will not build", "won't build", "no longer", "we stop", "we will stop", "we'll stop", "stop building", "stop selling", "not now", "not this year", "out of scope", "say no",
        "we do not", "we don't", "we are not", "we aren't", "we never", "we will never", "we'll never")
OWNER = ("owns", "owner", "owned by", "leads", "led by", "lead", "responsible", "accountable", "team will", "teams will", "squad", "runs")
RESULT = ("retention", "retain", "renewal", "renewals", "renew", "churn", "revenue", "margin", "usage", "active", "activation", "conversion", "convert", "adoption", "win rate", "nps", "satisfaction", "minutes", "hours", "saved", "cost", "tickets", "repeat", "payback", "customers")
MEASURE = ("measure", "measures", "measured", "metric", "we will know", "we'll know", "success is", "success means", "success looks")
CHANGE = ("if ", "unless", "assume", "assumes", "assumption", "assumptions", "revisit", "wrong", "change course", "risk", "risks", "signal", "stop if", "reconsider")


def _flat(text):
    out = []
    for ch in (text or "").lower().replace("\u2019", "'"):
        out.append(ch if ch.isalnum() or ch in "'%$" else " ")
    return " " + " ".join("".join(out).split()) + " "


def _has(flat, words):
    return any((" " + w.strip() + " ") in flat for w in words)


def lines_of(text):
    return [x.strip() for x in (text or "").replace("\r", "").split("\n") if x.strip()]


def is_point(line):
    """A list line: a dash, a dot, a star, or a number with a dot or bracket."""
    if line[:1] in ("-", "*", "\u2022", "\u2013"):
        return True
    i = 0
    while i < len(line) and line[i].isdigit():
        i += 1
    return 0 < i <= 2 and line[i:i + 1] in (".", ")")


def sentences(text):
    out = []
    for line in lines_of(text):
        body = line
        if is_point(line):
            body = line.lstrip("-*\u2022\u2013 0123456789.)").strip()
        cur = ""
        for i, ch in enumerate(body):
            cur += ch
            nxt = body[i + 1] if i + 1 < len(body) else " "
            if ch in ".!?" and nxt == " ":
                out.append(cur.strip())
                cur = ""
        if cur.strip():
            out.append(cur.strip())
    return [s for s in out if len(s.split()) >= 3]


def _digit(s):
    return any(ch.isdigit() for ch in s)


def _fits(cid, s):
    f = _flat(s)
    goal = bool(redpen._is_goal(s)) or _has(f, GOALISH)
    if cid == "problem":
        return _has(f, PROBLEM) and not goal and not _has(f, ("we will", "if"))
    if cid == "evidence":
        return (_digit(s) and not goal and not redpen._has_date(s) and not _has(f, ("we will",))) or _has(f, PROOF)
    if cid == "who":
        return _has(f, WHO)
    if cid == "choice":
        return _has(f, CHOICE) and not redpen._is_goal(s)
    if cid == "no":
        return _has(f, WONT)
    if cid == "owner":
        return _has(f, OWNER)
    if cid == "measure":
        return (_has(f, RESULT) and _digit(s) and (goal or _has(f, ("from", "to", "by")))) or (_has(f, MEASURE) and not redpen._is_output(s))
    if cid == "when":
        return bool(redpen._has_date(s))
    if cid == "wrong":
        return _has(f, CHANGE)
    return False


def cut(s, n=170):
    return s if len(s) <= n else s[:n].rsplit(" ", 1)[0] + "\u2026"


def read(text):
    """{"words", "items": [{id, name, found, quote, gap, rule, source, module}], "found", "gaps", "remarks": [str]}"""
    text = (text or "")[:MAX_TEXT]
    sents = sentences(text)
    points = [x for x in lines_of(text) if is_point(x)]
    will = [s for s in sents if _has(_flat(s), ("we will", "we'll"))]
    items = []
    for c in LIST:
        if c["id"] == "steps":
            n = len(points) if len(points) >= 2 else len(will)
            ok = 2 <= n <= 7
            quote = "%d steps found." % n if ok else ("%d steps: that is a list to choose from." % n if n > 7 else "")
        else:
            hit = [s for s in sents if _fits(c["id"], s)]
            ok, quote = bool(hit), cut(hit[0]) if hit else ""
        items.append({"id": c["id"], "name": c["name"], "found": ok, "quote": quote, "gap": c["gap"], "rule": c["rule"], "module": c["module"], "source": redpen.SRC[c["src"]] if c["src"] else None})
    remarks = []
    words = len(text.split())
    if words > ONE_PAGE:
        remarks.append("%d words. A one-pager has about 500. What could the reader do without?" % words)
    goals = [s for s in sents if redpen._is_goal(s)]
    if goals and not [i for i in items if i["id"] == "choice"][0]["found"]:
        remarks.append("This is a goal, not a way to get there: \u201c%s\u201d" % cut(goals[0], 120))
    buzz = redpen._has_phrase(redpen._norm(text), redpen.BUZZWORDS)
    if buzz:
        remarks.append("Words that could stand in any strategy: %s. Say what you mean by them here." % ", ".join("\u201c" + b + "\u201d" for b in buzz[:6]))
    n = len([i for i in items if i["found"]])
    return {"words": words, "items": items, "found": n, "gaps": len(items) - n, "remarks": remarks}


def markdown(title, text, r):
    out = ["# " + (title or "Strategy"), "", text.strip(), "", "---", "", "## What is on the page: %d of %d" % (r["found"], len(r["items"])), ""]
    for i in r["items"]:
        out.append("- [%s] **%s**: %s" % ("x" if i["found"] else " ", i["name"], ("\u201c" + i["quote"] + "\u201d" if i["quote"] and i["id"] != "steps" else i["quote"]) if i["found"] else i["gap"]))
    out += [""] + ["- " + m for m in r["remarks"]]
    out += ["", "Found by plain rules, not by AI. It can't tell whether the strategy is good. https://productexpert.yourupskill.com/#studio/paste"]
    return "\n".join(out) + "\n"
