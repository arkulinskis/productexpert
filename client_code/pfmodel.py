"""The Portfolio: the rules of the simulation (#portfolio). Pure Python without imports, used by the browser (the
example on the landing page and a visitor's own run) AND by server_code/Portfolio.py (members' runs), so there is one
set of numbers. A run is only {scn, truth, log}; everything else is worked out again from it by replay().

It is a teaching model, not a forecast. The rules, all shown to the learner (RULES below):
  time        a person gives one person-quarter of work a quarter. Someone who has just moved gives half in their first quarter.
  small team  fewer than MIN_TEAM people on a bet: half their time goes on covering for each other.
  upkeep      "Keep it running" needs a number of people. Each person missing adds 1 debt, each one over it repays 1.
              Every point of debt slows all other work by SLOW and adds LEAK to the share of revenue lost a quarter.
  today's     the first CORE_CAP person-quarters each add lasting revenue at the full rate, further ones at the low rate.
  new bets    first `test` person-quarters to find out if it works, then `build` to ship it. It earns from the next
              quarter. If the test said no and you ship it anyway, it earns WEAK of the plan. After its best date the
              plan loses LATE for every quarter.
  shared      a platform earns nothing itself; once built, work on the new bets goes FASTER.
  request     a customer deal the CEO wants, open for one quarter: all or nothing, then a lasting upkeep cost.
Money is in thousands of dollars a quarter. The result = all revenue in the run + one more year at the last rate, so
nobody wins by stripping the last quarter. Staff cost is the same whatever you choose, so it is left out.
"""

MIN_TEAM = 4
SLOW, SLOWEST = 0.02, 0.5
LEAK0, LEAK = 0.01, 0.002
CORE_CAP, CORE_HI, CORE_LO = 8, 14.0, 4.0
WEAK, LATE, FASTER = 0.10, 0.10, 0.25
RAMP = 0.5
WHY_MIN = 20

RULES = [
    ("People", "Everyone gives one quarter of work. Someone you have just moved gives half in their first quarter."),
    ("Small teams", "With fewer than 4 people on a bet, half the time goes on covering for each other."),
    ("Keep it running", "Each person missing adds a point of debt; each extra person repays one. A point slows all other work by 2% and loses you another 0.2% of today's revenue every quarter."),
    ("Today's product", "The first 8 people each add $14k a quarter that lasts. After that, $4k each."),
    ("New bets", "First the work to find out, then the work to build. It earns from the quarter after it ships. A bet that failed its test still ships if you insist, and earns a tenth of the plan. After its best date the plan loses 10% a quarter."),
    ("Shared platform", "Earns nothing itself. Once built, work on new bets goes 25% faster."),
    ("The result", "All revenue in the run plus one more year at the final rate, so emptying the last quarter doesn't help."),
]


def _bet(bid, name, short, line, test, build, pay, chance, by):
    return {"id": bid, "kind": "bet", "name": name, "short": short, "line": line, "test": test, "build": build, "pay": pay, "chance": chance, "by": by}


KEEP: dict = {"id": "keep", "kind": "keep", "name": "Keep it running", "short": "Keep running", "line": "Support, security, reliability, old code."}
CORE: dict = {"id": "core", "kind": "core", "name": "Today's product", "short": "Today's product", "line": "Better for the customers who already pay."}


def _plat(build):
    return {"id": "plat", "kind": "plat", "name": "Shared platform", "short": "Platform", "line": "Parts that every new bet can reuse.", "build": build}


SCENARIOS: list = [
    {"id": "invoice", "title": "The invoicing company", "paid": False, "quarters": 6, "people": 32, "base": 4200, "need": 8, "debt": 3,
     "blurb": "32 people, six quarters, and a plan that gives everyone a little. One request from the CEO.",
     "brief": ["You have just been made Director of Product at a company that sells invoicing software to small firms. It earns $4.2 million a quarter, and that slips a little every quarter.",
               "Your predecessor said yes to everyone. All six pieces of work have people. None has enough."],
     "bets": [_bet("selfserve", "Self-serve start", "Self-serve", "Small firms sign up and pay without a sales call.", 7, 16, 620, 0.40, 4),
              _bet("assist", "Collections assistant", "Assistant", "Drafts the reminder for every late invoice.", 6, 20, 760, 0.35, 5),
              _bet("market", "Accountant marketplace", "Marketplace", "Customers find an accountant inside the product.", 9, 26, 900, 0.25, 6),
              _plat(18)],
     "start": {"keep": 5, "core": 7, "selfserve": 5, "assist": 5, "market": 5, "plat": 5},
     "events": {3: {"kind": "deal", "need": 6, "cash": 600, "upkeep": 2, "from": "The CEO",
                    "text": "Just this once: our largest prospect signs this quarter if we build their approval flow. Six people would do it. I told them we would look at it."}}},
    {"id": "clinic", "title": "The clinic scheduler", "paid": True, "quarters": 8, "people": 44, "base": 6400, "need": 11, "debt": 6,
     "blurb": "44 people, eight quarters. In the fourth, finance takes eight of them away.",
     "brief": ["You lead product at a company whose software books appointments for clinics. It earns $6.4 million a quarter. The system is old and outages have started to reach the news in your customers' towns.",
               "The plan you inherit was written for a bigger team than you will have by the end."],
     "bets": [_bet("remind", "Two-way reminders", "Reminders", "Patients move their own appointment by text.", 6, 18, 720, 0.45, 4),
              _bet("intake", "Digital intake", "Intake", "Forms filled in before the visit.", 8, 24, 980, 0.35, 5),
              _bet("groups", "Clinic groups", "Groups", "One view for owners of many clinics.", 10, 34, 1500, 0.30, 7),
              _plat(24)],
     "start": {"keep": 7, "core": 10, "remind": 7, "intake": 7, "groups": 7, "plat": 6},
     "events": {3: {"kind": "deal", "need": 8, "cash": 1100, "upkeep": 3, "from": "The head of sales",
                    "text": "One hospital group will sign now if we connect to their old records system. Eight people, one quarter. It closes the year for us."},
                4: {"kind": "people", "change": -8, "from": "The finance director",
                    "text": "The company missed its plan. From this quarter you have 36 people, not 44. Tell me what stops."}}},
    {"id": "freight", "title": "The freight platform", "paid": True, "quarters": 10, "people": 56, "base": 9000, "need": 13, "debt": 4,
     "blurb": "56 people, ten quarters, twelve new hires you must find work for, and two requests.",
     "brief": ["You lead product at a company that matches freight with trucks. It earns $9 million a quarter. The board has money to invest and wants to hear about new business.",
               "More people arrive in the third quarter. New people are slow at first, whoever they join."],
     "bets": [_bet("quote", "Instant quotes", "Quotes", "A price in seconds instead of a call back.", 8, 24, 1100, 0.45, 4),
              _bet("pay", "Faster pay for drivers", "Driver pay", "Drivers are paid the same day, for a fee.", 10, 30, 1500, 0.35, 6),
              _bet("route", "Return loads", "Return loads", "Fill the empty trip home.", 12, 44, 2400, 0.30, 8),
              _plat(32)],
     "start": {"keep": 9, "core": 13, "quote": 9, "pay": 9, "route": 8, "plat": 8},
     "events": {3: {"kind": "people", "change": 12, "from": "The chief executive",
                    "text": "The board approved your hires. Twelve people join this quarter. Everyone wants them."},
                5: {"kind": "deal", "need": 8, "cash": 1000, "upkeep": 3, "from": "The chief executive",
                    "text": "A retailer wants its own booking screens. Eight people for a quarter and they sign. Just this once."},
                8: {"kind": "deal", "need": 9, "cash": 800, "upkeep": 3, "from": "The head of sales",
                    "text": "Remember the retailer? Their rival wants the same, with changes. Nine people this time."}}},
]
SCN: dict = {s["id"]: s for s in SCENARIOS}


def plots(scn):
    """The pieces of work, in the order they are shown."""
    return [KEEP, CORE] + list(scn["bets"])


def deal_of(scn, q):
    e = scn["events"].get(q)
    return e if e and e["kind"] == "deal" else None


def headcount(scn, q):
    n = scn["people"]
    for k in scn["events"]:
        e = scn["events"][k]
        if e["kind"] == "people" and k <= q:
            n += e["change"]
    return n


def clean_alloc(scn, q, alloc):
    """(alloc with whole numbers for every open piece of work, problem or None)."""
    ids = [p["id"] for p in plots(scn)] + (["deal"] if deal_of(scn, q) else [])
    out: dict = {}
    for i in ids:
        try:
            v = int((alloc or {}).get(i) or 0)
        except (TypeError, ValueError):
            return None, "People must be whole numbers."
        if v < 0:
            return None, "A team can't have fewer than zero people."
        out[i] = v
    if sum(out.values()) > headcount(scn, q):
        return None, "That is more people than you have."
    return out, None


def effort(now, before, minimum):
    """Person-quarters one team really gives: newcomers give half, a team under the minimum loses half again."""
    stay = min(now, before)
    e = stay + RAMP * (now - stay)
    return e * 0.5 if minimum and 0 < now < MIN_TEAM else e


def speed_of(debt):
    return max(SLOWEST, 1.0 - SLOW * debt)


def pay_of(p, truth, shipped_q):
    late = max(0, shipped_q - p["by"])
    return p["pay"] * max(0.0, 1 - LATE * late) * (1.0 if truth else WEAK)


def replay(run, extra=None):
    """Play the whole log again. extra = {piece of work: person-quarters added every quarter (may be negative)}: the
    what-if behind "what you starved"."""
    scn = SCN[run["scn"]]
    extra = extra or {}
    base, debt, need = float(scn["base"]), float(scn["debt"]), scn["need"]
    before = dict(scn["start"])
    bets: dict = {p["id"]: {"tested": 0.0, "built": 0.0, "known": None, "known_q": None, "shipped": None, "earn": 0.0, "after_no": 0.0}
            for p in scn["bets"]}
    total = 0.0
    quarters: list = []
    for i, entry in enumerate(run["log"]):
        q, alloc = i + 1, entry["alloc"]
        deal = deal_of(scn, q)
        speed = speed_of(debt)
        platform = bets["plat"]["shipped"] is not None
        cash, notes = 0.0, []
        moved = sum(max(0, alloc.get(k, 0) - before.get(k, 0)) for k in alloc)
        eff: dict = {}
        for k in alloc:
            e = effort(alloc[k], before.get(k, 0), k not in ("keep", "core", "deal"))
            eff[k] = max(0.0, e + extra.get(k, 0))
        # revenue this quarter comes from what was already there
        earned = base + sum(b["earn"] for b in bets.values())
        # keep it running
        gap = need - eff["keep"]
        old_debt = debt
        debt = max(0.0, debt + gap)
        if debt > old_debt:
            notes.append({"id": "keep", "tone": "bad", "text": "Upkeep needed %s people's work and got %s. Debt rose from %s to %s." % (num(need), num(eff["keep"]), num(old_debt), num(debt))})
        elif debt < old_debt:
            notes.append({"id": "keep", "tone": "good", "text": "Upkeep got more than it needed. Debt fell from %s to %s." % (num(old_debt), num(debt))})
        # today's product
        w = eff["core"] * speed
        gain = min(w, CORE_CAP) * CORE_HI + max(0.0, w - CORE_CAP) * CORE_LO
        lost = base * (LEAK0 + LEAK * debt)
        notes.append({"id": "core", "tone": "good" if gain >= lost else "bad",
                      "text": "Today's product: %s a quarter won, %s lost to erosion and debt." % (money(gain), money(lost))})
        # bets
        for p in scn["bets"]:
            b = bets[p["id"]]
            if b["shipped"] is not None:
                continue
            work = eff.get(p["id"], 0.0) * speed * (1 + FASTER if platform and p["kind"] == "bet" else 1)
            if p["kind"] == "bet" and b["known"] is False:
                b["after_no"] += eff.get(p["id"], 0.0)
            if work <= 0:
                continue
            if p["kind"] == "bet" and b["known"] is None:
                used = min(work, p["test"] - b["tested"])
                b["tested"] += used
                work -= used
                if b["tested"] >= p["test"] - 1e-6:
                    b["tested"] = float(p["test"])
                    b["known"], b["known_q"] = bool(run["truth"].get(p["id"])), q
                    notes.append({"id": p["id"], "tone": "good" if b["known"] else "bad", "text": "%s: the test is in. %s" % (
                        p["name"], "Customers want it and pay." if b["known"] else "They don't want it enough to pay. Built anyway, it would earn a tenth of the plan.")})
            b["built"] = min(float(p["build"]), b["built"] + work)
            if b["built"] >= p["build"] - 1e-6:
                b["shipped"] = q
                if p["kind"] == "bet":
                    b["earn"] = pay_of(p, b["known"], q)
                    notes.append({"id": p["id"], "tone": "good" if b["known"] else "bad", "text": "%s shipped. From next quarter it earns %s a quarter%s." % (
                        p["name"], money(b["earn"]), "" if q <= p["by"] else ", less than planned because it came after quarter %d" % p["by"])})
                else:
                    notes.append({"id": p["id"], "tone": "good", "text": "The shared platform is ready. New bets now go 25% faster."})
        # the request
        if deal:
            if alloc["deal"] >= deal["need"]:
                cash = float(deal["cash"])
                need += deal["upkeep"]
                notes.append({"id": "deal", "tone": "mixed", "text": "The deal signed: %s, once. Upkeep needs %d more people from now on." % (money(cash), deal["upkeep"])})
            elif alloc["deal"] > 0:
                notes.append({"id": "deal", "tone": "bad", "text": "The request needed %d people and got %d. It didn't ship, and that quarter of their work is gone." % (deal["need"], alloc["deal"])})
            else:
                notes.append({"id": "deal", "tone": "mixed", "text": "You said no to the request. The %s went elsewhere." % money(deal["cash"])})
        base = max(0.0, base + gain - lost)
        total += earned + cash
        quarters.append({"q": q, "revenue": earned + cash, "earned": earned, "cash": cash, "debt": debt, "need": need, "moved": moved,
                         "lost_moving": moved * RAMP, "notes": notes, "alloc": dict(alloc), "why": entry.get("why") or "", "base": base,
                         "gain": gain, "lost": lost, "speed": speed, "rate": base + sum(b["earn"] for b in bets.values()),
                         "bets": {k: dict(b) for k, b in bets.items()}})
        before = {k: alloc[k] for k in alloc if k != "deal"}
    rate = base + sum(b["earn"] for b in bets.values())
    return {"base": base, "debt": debt, "need": need, "before": before, "bets": bets, "total": total, "rate": rate,
            "value": total + 4 * rate, "quarters": quarters}


def view(run):
    """What the learner may see now. Nothing here gives away a test that isn't finished."""
    scn = SCN[run["scn"]]
    r = replay(run)
    q = len(run["log"]) + 1
    done = q > scn["quarters"]
    shown_q = min(q, scn["quarters"])
    out = []
    for p in plots(scn):
        x: dict = {"id": p["id"], "kind": p["kind"], "name": p["name"], "short": p["short"], "line": p["line"], "people": r["before"].get(p["id"], 0)}
        if p["id"] in r["bets"]:
            b = r["bets"][p["id"]]
            x.update({"test": p.get("test", 0), "build": p["build"], "pay": p.get("pay", 0), "chance": p.get("chance", 1), "by": p.get("by"),
                      "tested": b["tested"], "built": b["built"], "known": b["known"], "shipped": b["shipped"], "earn": b["earn"]})
        out.append(x)
    ev = None if done else scn["events"].get(q)
    if ev and ev["kind"] == "deal":
        out.append({"id": "deal", "kind": "deal", "name": "The request", "short": "Request", "line": "One quarter only. %d people or nothing." % ev["need"],
                    "people": 0, "need": ev["need"], "cash": ev["cash"], "upkeep": ev["upkeep"]})
    return {"scn": scn["id"], "title": scn["title"], "brief": list(scn["brief"]), "q": shown_q, "quarters": scn["quarters"], "done": done,
            "people": headcount(scn, shown_q), "debt": r["debt"], "need": r["need"], "speed": speed_of(r["debt"]), "base": r["base"],
            "rate": r["rate"], "bets": out, "history": r["quarters"], "event": dict(ev) if ev else None,
            "platform": r["bets"]["plat"]["shipped"] is not None}


def forecast(v, alloc):
    """What this quarter's plan would do, from what the learner knows: {id: {eff, text, low}}. v = view(run)."""
    out: dict = {}
    for x in v["bets"]:
        n = int(alloc.get(x["id"]) or 0)
        e = effort(n, x["people"], x["kind"] in ("bet", "plat"))
        w = e * v["speed"]
        low, text = False, ""
        if x["kind"] == "keep":
            d = max(0.0, v["debt"] + v["need"] - e)
            low = e < v["need"]
            text = "Needs %s, gets %s. Debt %s." % (num(v["need"]), num(e), "stays at %s" % num(d) if abs(d - v["debt"]) < 0.05 else ("rises to %s" if d > v["debt"] else "falls to %s") % num(d))
        elif x["kind"] == "core":
            gain = min(w, CORE_CAP) * CORE_HI + max(0.0, w - CORE_CAP) * CORE_LO
            text = "Adds %s a quarter." % money(gain)
        elif x["kind"] == "deal":
            low = 0 < n < x["need"]
            text = "%s, once. Then %d more people on upkeep for good." % (money(x["cash"]), x["upkeep"]) if n >= x["need"] else (
                "Needs %d. With %d it fails and the work is lost." % (x["need"], n) if n else "Nobody on it means no.")
        elif x.get("shipped"):
            text = "Shipped. Earns %s a quarter by itself." % money(x["earn"]) if x["kind"] == "bet" else "Built. New bets go 25% faster."
        else:
            if v["platform"] and x["kind"] == "bet":
                w *= 1 + FASTER
            left_test = max(0.0, x["test"] - x["tested"]) if x["known"] is None and x["kind"] == "bet" else 0.0
            left = left_test + x["build"] - x["built"]
            low = 0 < n < MIN_TEAM
            if not n:
                text = "Waits." if x["known"] is not False else "Stopped."
            elif w >= left - 1e-6:
                text = "Ships this quarter."
            elif left_test:
                text = "Answer this quarter." if w >= left_test - 1e-6 else "%s of %s to an answer." % (num(x["tested"] + w), num(x["test"]))
            else:
                text = "%s of %s built after this quarter." % (num(x["built"] + w), num(x["build"]))
            if low:
                text += " Under 4 people: half speed."
        out[x["id"]] = {"eff": e, "text": text, "low": low}
    return out


# ------------------------------------------------------------------------------------------- the debrief
def rule_plan(run_log_view):
    """A plain rule a careful director could follow, using only what is known at the time: upkeep first, test the two
    best chances, build what passed, stop what failed, the rest to today's product. Says no to every request."""
    v = run_log_view
    left = v["people"]
    a: dict = {x["id"]: 0 for x in v["bets"]}
    want = int(v["need"] + (3 if v["debt"] > 4 else 1 if v["debt"] > 0 else 0) + 0.99)
    a["keep"] = min(left, want)
    left -= a["keep"]
    left -= min(left, 6)          # held back for today's product
    core = 6
    open_bets = [x for x in v["bets"] if x["kind"] == "bet" and not x["shipped"] and x["known"] is not False]

    def worth(x):
        chance = 1.0 if x["known"] else x["chance"]
        todo = (0 if x["known"] else x["test"] - x["tested"]) + x["build"] - x["built"]
        return chance * x["pay"] / max(1.0, todo)
    open_bets.sort(key=worth, reverse=True)
    for x in open_bets[:2]:
        todo = (x["build"] - x["built"]) if x["known"] else (x["test"] - x["tested"]) * 1.4 + 1
        n = int(min(left, max(MIN_TEAM, todo * 1.2 / v["speed"] + 0.99)))
        if n < MIN_TEAM:
            continue
        a[x["id"]] = n
        left -= n
    a["core"] = core + left
    return a


def even_plan(v):
    ids = [x["id"] for x in v["bets"] if x["kind"] != "deal" and not x.get("shipped")]
    n, over = v["people"] // len(ids), v["people"] % len(ids)
    a: dict = {x["id"]: 0 for x in v["bets"]}
    for i, k in enumerate(ids):
        a[k] = n + (1 if i < over else 0)
    return a


def held_plan(v):
    """The plan you inherited, never changed (a cut comes off every team in turn; newcomers go to today's product)."""
    a: dict = {x["id"]: x["people"] for x in v["bets"]}
    diff = v["people"] - sum(a.values())
    ids = [x["id"] for x in v["bets"] if x["kind"] != "deal"]
    i = 0
    while diff < 0:
        k = ids[i % len(ids)]
        if a[k] > 0:
            a[k] -= 1
            diff += 1
        i += 1
    a["core"] += diff
    return a


PLANS: dict = {"held": held_plan, "even": even_plan, "rule": rule_plan}


def auto_run(scn_id, truth, plan, quarters=None):
    """A whole run played by one of PLANS in the same world."""
    run: dict = {"scn": scn_id, "truth": truth, "log": []}
    for _ in range(quarters or SCN[scn_id]["quarters"]):
        v = view(run)
        run["log"].append({"alloc": PLANS[plan](v), "why": ""})
    return run


def debrief(run):
    """After the last quarter: the result, the same world played by three simple plans, what four more (or four fewer)
    people on each piece of work would have changed, and where work was lost. All of it computed by replay()."""
    scn, r = SCN[run["scn"]], replay(run)
    compare: list = [{"id": "you", "name": "You", "value": r["value"]}]
    for k, name in [("held", "The plan you inherited, never changed"), ("even", "Everyone spread evenly"), ("rule", "Upkeep first, test two, build what passed")]:
        compare.append({"id": k, "name": name, "value": replay(auto_run(run["scn"], run["truth"], k))["value"]})
    starved: list = []
    for p in plots(scn):
        more = replay(run, {p["id"]: 4})["value"] - r["value"]
        less = r["value"] - replay(run, {p["id"]: -4})["value"]
        worked = sum(q["alloc"].get(p["id"], 0) for q in r["quarters"])
        starved.append({"id": p["id"], "name": p["name"], "more": more, "less": less, "spent": worked,
                        "works": run["truth"].get(p["id"]) if p["kind"] == "bet" else None,
                        "known_q": r["bets"][p["id"]]["known_q"] if p["id"] in r["bets"] else None,
                        "shipped": r["bets"][p["id"]]["shipped"] if p["id"] in r["bets"] else None})
    starved.sort(key=lambda x: x["more"], reverse=True)
    late = [{"name": p["name"], "work": r["bets"][p["id"]]["after_no"]} for p in scn["bets"] if r["bets"][p["id"]]["after_no"] > 0.01]
    works = [p["name"] for p in scn["bets"] if p["kind"] == "bet" and run["truth"].get(p["id"])]
    return {"value": r["value"], "total": r["total"], "rate": r["rate"], "start": scn["base"], "debt": r["debt"], "debt0": scn["debt"],
            "compare": compare, "starved": starved, "moved": sum(q["moved"] for q in r["quarters"]),
            "lost_moving": sum(q["lost_moving"] for q in r["quarters"]), "after_no": late, "works": works,
            "tested": len([1 for p in scn["bets"] if p["kind"] == "bet" and r["bets"][p["id"]]["known"] is not None]),
            "score": score_of(compare)}


def score_of(compare):
    """0-100: 50 = as good as the best of the three simple plans, 0 = no better than the worst of them. Linear in between
    and beyond, so beating the best plan is what earns more than 50."""
    you = compare[0]["value"]
    others = [c["value"] for c in compare[1:]]
    lo, hi = min(others), max(others)
    if hi - lo < 1:
        return 50
    return int(max(0, min(100, round(50.0 * (you - lo) / (hi - lo)))))


CRITERIA = ["My notes name what I was starving, not only what I was feeding",
            "I wrote what evidence would make me move people, before I had it",
            "I gave a reason for the request that the person asking would accept",
            "Someone else could take over from my notes"]


def num(x):
    s = "%.1f" % x
    return s[:-2] if s.endswith(".0") else s


def money(k):
    """Thousands of dollars as text: 620 -> $620k, 4200 -> $4.2M."""
    sign = "-" if k < -0.5 else ""
    k = abs(k)
    if k >= 999.5:
        s = "%.2f" % (k / 1000.0)
        s = s.rstrip("0").rstrip(".")
        return "%s$%sM" % (sign, s)
    return "%s$%dk" % (sign, int(round(k)))
