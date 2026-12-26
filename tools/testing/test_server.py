"""Server tests against the strict mock of Anvil (tools/testing/mock).

    python tools/testing/test_server.py          -> prints ALL OK, or the first failure

call(name, ...) runs a server function the way the browser does: by name, with require_user enforced,
and the reply must be JSON (a datetime or a row in a reply fails here, like it would break the page).
Add tests for every new server function: the happy path, bad input, and someone who isn't allowed.
"""
import datetime as dt
import importlib
import json
import os
import pathlib
import shutil
import sys
import tempfile

HERE = pathlib.Path(__file__).resolve().parent
PROJECT = HERE.parents[1]
_tmp = pathlib.Path(tempfile.mkdtemp())
shutil.copytree(PROJECT / "server_code", _tmp / "app")
for _name in ("pfmodel.py", "storykit.py"):
    shutil.copy(PROJECT / "client_code" / _name, _tmp / "app" / _name)
shutil.copy(PROJECT / "client_code" / "redpen.py", _tmp / "app" / "redpen.py")  # a client module the server imports (one package in Anvil)
(_tmp / "app" / "__init__.py").write_text("")
os.environ["ANVIL_APP_YAML"] = str(PROJECT / "anvil.yaml")  # the mock's tables follow the app's own schema
sys.path[:0] = [str(HERE / "mock"), str(_tmp)]
import anvil.server  # noqa: E402
import anvil.users  # noqa: E402
import anvil.secrets  # noqa: E402
anvil.secrets.SECRETS["admin_emails"] = "admin@example.com"  # the App Secret, faked
from anvil.tables import app_tables as T  # noqa: E402

M = {p.stem: importlib.import_module("app." + p.stem) for p in sorted((PROJECT / "server_code").glob("*.py"))}
now = dt.datetime.now(dt.timezone.utc)


def call(name, *args):
    r = anvil.server.call(name, *args)
    json.dumps(r)  # strict: must be JSON-able
    return r


def as_user(row):
    anvil.users.CURRENT[0] = row
    anvil.server.session.use(row.get_id() if row is not None else None)


def denied(name, *args):
    try:
        call(name, *args)
    except anvil.server.PermissionDenied:
        return True
    return False


def ok(r, msg=""):
    assert isinstance(r, dict) and r.get("ok"), (msg, r)
    return r


def bad(r, msg=""):
    assert isinstance(r, dict) and r.get("ok") is False and r.get("error"), (msg, r)
    return r


def person(email, name=None, **kw):
    return T.users.add_row(email=email, enabled=True, signed_up=now, display_name=name, **kw)


# ---------------------------------------------------------------------------------- accounts
admin = person("admin@example.com", "The Admin")
ana = person("ana@example.com", "Ana")
bob = person("bob@example.com")

as_user(None)
assert call("get_me") is None
assert denied("update_profile", "X")
as_user(admin)
assert call("get_me")["is_admin"] is True, "ADMIN_EMAILS become admins on first sign-in"
as_user(ana)
me = call("get_me")
assert me["name"] == "Ana" and me["is_admin"] is False
assert ana["last_seen"] is not None
as_user(bob)
assert call("get_me")["name"] == "", "a name never comes from the email"
bad(call("update_profile", " x "))
assert ok(call("update_profile", "  Bob   Stone "))["me"]["name"] == "Bob Stone"

# ---------------------------------------------------------------------------------- feedback
as_user(None)
bad(call("submit_feedback", "bug", "hi"))
ok(call("submit_feedback", "bug", "The button is broken", "guest@example.com", {"page": "#home", "evil": "x" * 9999}))
fb = T.feedback.search()[0]
assert fb["name"] == "Guest" and fb["email"] == "guest@example.com" and "evil" not in fb["context"] and fb["status"] == "new"
for i in range(4):
    ok(call("submit_feedback", "idea", "Idea number %d" % i))
bad(call("submit_feedback", "idea", "One too many this hour"), "rate limit")
as_user(ana)
ok(call("submit_feedback", "nonsense-kind", "Signed-in feedback"))
assert T.feedback.get(message="Signed-in feedback")["kind"] == "other"
assert denied("list_feedback")
as_user(admin)
lst = call("list_feedback")
assert lst["counts"]["new"] == 6 and len(lst["items"]) == 6
fid = lst["items"][0]["id"]
ok(call("set_feedback_status", fid, "done", "Fixed it"))
assert call("list_feedback", "done")["items"][0]["note"] == "Fixed it"
bad(call("set_feedback_status", fid, "weird"))
bad(call("set_feedback_status", "nope", "done"))
ok(call("delete_feedback", fid))
assert len(call("list_feedback")["items"]) == 5

# ---------------------------------------------------------------------------------- admin
as_user(ana)
for fn, args in [("admin_overview", ()), ("list_users", ()), ("set_admin", (bob.get_id(), True)), ("demo_load", ()), ("demo_remove", ())]:
    assert denied(fn, *args), fn
as_user(admin)
ov = call("admin_overview")
assert ov["users"] == 3 and ov["admins"] == 1 and ov["feedback_new"] == 5 and ov["learners"] == 0
assert len(call("list_users")["users"]) == 3 and len(call("list_users", "bob")["users"]) == 1
ok(call("set_admin", bob.get_id(), True))
assert bob["is_admin"] is True
bad(call("set_admin", admin.get_id(), False), "can't remove your own admin")
ok(call("set_enabled", bob.get_id(), False))
assert bob["enabled"] is False
bad(call("set_enabled", admin.get_id(), False))
ok(call("set_enabled", bob.get_id(), True))
ok(call("set_admin", bob.get_id(), False))
assert bob["is_admin"] is False

# ---------------------------------------------------------------------------------- demo data
K = M["Curriculum"]
as_user(None)
hon = call("get_honour_roll")
assert M["DemoData"].state() == "loaded", "demo loads on first visit"
assert len(hon["items"]) == 5 and all(i["demo"] for i in hon["items"])
as_user(admin)
ok(call("demo_remove"))
assert M["DemoData"].state() == "removed" and not T.users.search(is_demo=True) and not T.credentials.search()
as_user(None)
call("get_honour_roll")
assert M["DemoData"].state() == "removed", "removed demo data doesn't come back by itself"
as_user(admin)
ok(call("demo_load"))
n_creds = len(T.credentials.search())
ok(call("demo_load"))
assert len(T.credentials.search()) == n_creds, "reloading replaces the demo instead of doubling it"
assert call("get_credential", M["DemoData"].FELLOW_CODE)["title"] == "Director of Product"

# ---------------------------------------------------------------------------------- curriculum (public)
assert len(K.TRACKS) == 10 and len(K.MODULES) == 40
W = M["content_worked"]
assert set(W.WORKED) | set(W.EXTRA_CALLS) | set(W.EXTRA_CASES) <= set(K.MODULES), "worked/extra ids are real modules"
for mid, m in K.MODULES.items():
    assert len(m["cards"]) >= 5 and len(m["calls"]) == 4 and len(m["challenge"]["rubric"]) >= 4, mid
    wk = m.get("worked")
    assert wk and wk["title"] and wk["setup"] and len(wk["steps"]) >= 4 and wk["result"], "worked example: " + mid
    assert len(set(m["cases"])) == len(m["cases"]), mid
    assert all(c in M["content_cases"].CASE_BY_ID for c in m["cases"]), mid
    assert m["fig"] and m["challenge"]["fig"] and len(m["sources"]) >= 2, mid
    assert not m.get("lab") or m["lab"] in M["Labs"].LAB_BY_ID, mid
for t in K.TRACKS:
    assert len(t["capstone"]["rubric"]) >= 4 and t["fig"]
assert len(set(K.CHALLENGES)) == 40 + 10
assert len(K.ITEMS) == 40 * 10
assert all("%s:a3" % mid in K.ITEMS and "%s:a4" % mid in K.ITEMS for mid in K.MODULES), "a1-a3 ids stay stable, a4 appended"
as_user(None)
cat = call("get_catalog")
assert len(cat["tracks"]) == 10 and "status" not in cat["tracks"][0] and cat["totals"]["items"] == len(K.ITEMS)
assert cat["totals"]["examples"] == 40 and cat["tracks"][-1]["id"] == "com"
tr = ok(call("get_track", "dsc"))["track"]
assert tr["code"] == "DSC" and len(tr["modules"]) == 4 and "status" not in tr
bad(call("get_track", "nope"))
mod = ok(call("get_module", "dsc-experiments"))["module"]
assert mod["briefing"] and mod["sources"] and mod["next"]["id"] == "dsc-pmf" and mod["lab"] == "peek" and mod["reading"] and "status" not in mod
assert mod["worked"]["steps"] and mod["advice"] == 4 and any(c["id"] == "amazondvd" for c in mod["cases"])
nm = ok(call("get_module", "com-pricetest"))["module"]
assert nm["track"]["id"] == "com" and nm["worked"]["title"] and nm["lab"] == "price" and nm["reading"]
bad(call("get_module", "nope"))
cs = call("get_cases")["cases"]
assert len(cs) >= 29 and any(c["modules"] for c in cs)
assert all(c["sources"] for c in M["content_cases"].CASES)
case = ok(call("get_case", "sonos"))["case"]
assert case["story"] and case["sources"] and case["next"]
bad(call("get_case", "nope"))
for fn, args in [("get_dashboard", ()), ("get_study", ("review",)), ("rate_item", ("core-toolkit:c1", True)), ("mark_read", ("core-toolkit",)),
                 ("get_challenge", ("ch-core-toolkit",)), ("submit_challenge", ("ch-core-toolkit", "x" * 50, [True])), ("get_exam", ("core",)),
                 ("submit_exam", ("x", {}, "y", [], True)), ("my_credentials", ()), ("admin_credentials", ()), ("admin_set_revoked", ("x", True)),
                 ("toggle_bookmark", ("inspired",)), ("save_lab_run", ("peek", 100)), ("get_plan", ()), ("save_plan", ("pm", 5, "director")),
                 ("restart_plan", ())]:
    assert denied(fn, *args), fn
nf = call("get_credential", "PXP-NOPE-0000-AAAAAA")
assert nf["found"] is False

# ---------------------------------------------------------------------------------- learning
as_user(ana)
today = dt.date.today().isoformat()
d = call("get_dashboard", today)
assert d["due"] == 0 and d["next"]["id"] == "core-toolkit" and d["me"]["rank"]["rank"] == "Associate PM" and len(d["tracks"]) == 10
assert len(d["honour"]) >= 1 and d["case"]["id"]
st = ok(call("get_study", "core-toolkit", today))
assert len(st["items"]) == len(K.module_items("core-toolkit")) and all(i["box"] is None for i in st["items"])
assert any(i["kind"] == "advice" and "sound" in i for i in st["items"])
bad(call("get_study", "nope"))
bad(call("rate_item", "nope:c1", True))
r1 = ok(call("rate_item", "core-toolkit:c1", True, today))
assert r1["box"] == 1 and r1["due"] > today and not r1["module_completed"]
r2 = ok(call("rate_item", "core-toolkit:c2", False, today))
assert r2["box"] == 0 and r2["due"] == today
assert ok(call("get_study", "review", today))["items"][0]["id"] == "core-toolkit:c2", "a missed card is due today"
ok(call("rate_item", "core-toolkit:c1", False, today))
assert T.card_state.get(user=ana, item="core-toolkit:c1")["lapses"] == 1
bad(call("mark_read", "nope"))
assert ok(call("mark_read", "core-toolkit", today))["first"] is True
assert ok(call("mark_read", "core-toolkit", today))["first"] is False
ch = ok(call("get_challenge", "ch-core-toolkit"))
assert ch["challenge"]["criteria"] and ch["best"] == 0 and ch["module"]["id"] == "core-toolkit"
bad(call("get_challenge", "cap-core"), "capstones are only in exams")
bad(call("submit_challenge", "ch-core-toolkit", "too short", [True]))
low = ok(call("submit_challenge", "ch-core-toolkit", "I would delegate the pricing test and slow down the acquisition.", [True, False, False, False, False], today))
assert low["score"] == 20 and not low["passed"]
hi = ok(call("submit_challenge", "ch-core-toolkit", "Pricing test delegated this week; acquisition gets diligence and a board date; commissions wait.", [True, True, True, True, "yes"], today))
assert hi["score"] == 100 and hi["passed"] and not hi["module_completed"], "cards are not all learned yet"
for item in K.module_items("core-toolkit"):
    last = ok(call("rate_item", item, True, today))
assert last["module_completed"] and last["module_title"]
assert T.module_progress.get(user=ana, module="core-toolkit")["completed_at"] is not None
assert ana["xp"] > 0 and ana["streak"] == 1
assert call("get_me")["xp"] == ana["xp"]
d = call("get_dashboard", today)
assert d["modules_done"] == 1 and d["next"]["id"] == "core-judgement"
assert ok(call("get_module", "core-toolkit"))["module"]["status"]["complete"]
assert ok(call("get_track", "core"))["track"]["status"]["modules_done"] == 1
assert call("get_dashboard", "1999-01-01")["me"]["xp"] == ana["xp"], "a silly client date falls back to UTC"
as_user(bob)
assert call("get_dashboard", today)["modules_done"] == 0, "progress is per person"

# ---------------------------------------------------------------------------------- exams + credentials
as_user(ana)
locked = ok(call("get_exam", "core"))
assert locked["state"] == "locked" and len(locked["missing"]) == 3
bad(call("get_exam", "nope"))
# complete every Foundations module the quick way (read + challenge + learn all)
for mid in K.TRACK_BY_ID["core"]["modules"]:
    ok(call("mark_read", mid, today))
    ok(call("submit_challenge", K.MODULES[mid]["challenge"]["id"], "A considered answer that covers the main points well.", [True] * 6, today))
    for item in K.module_items(mid):
        ok(call("rate_item", item, True, today))
ex = ok(call("get_exam", "core"))
assert ex["state"] == "ready" and len(ex["items"]) == K.EXAM_ITEMS and ex["capstone"]["criteria"] and "model" not in ex["capstone"]
assert ok(call("get_exam", "core"))["exam_id"] == ex["exam_id"], "an open exam is reused"
ratings = {i["id"]: True for i in ex["items"]}
as_user(bob)
bad(call("submit_exam", ex["exam_id"], ratings, "x" * 100, [True] * 5, True), "someone else's exam")
as_user(ana)
bad(call("submit_exam", ex["exam_id"], ratings, "x" * 100, [True] * 5, False), "honour code")
bad(call("submit_exam", ex["exam_id"], {}, "x" * 100, [True] * 5, True), "every item rated")
bad(call("submit_exam", ex["exam_id"], ratings, "short", [True] * 5, True), "scenario answer")
half = dict(ratings)
for k in list(half)[:4]:
    half[k] = False
res = ok(call("submit_exam", ex["exam_id"], half, "My plan for the first ninety days covers safety, guidance, the product line and the team." * 2, [True] * 5, True, today))
assert not res["passed"] and res["drill"] == 67 and res["code"] is None
bad(call("submit_exam", ex["exam_id"], ratings, "x" * 100, [True] * 5, True), "already submitted")
assert ok(call("get_exam", "core"))["state"] == "cooldown"
assert T.card_state.get(user=ana, item=list(half)[0])["box"] == 0, "missed exam items go back to box 0"
for r in T.exams.search(user=ana):  # pretend the cooldown has passed
    r["finished"] = r["finished"] - dt.timedelta(hours=1)
ex2 = ok(call("get_exam", "core"))
assert ex2["state"] == "ready" and ex2["exam_id"] != ex["exam_id"]
first = ok(call("reveal_exam", ex2["exam_id"], "The first answer, written before seeing anything. " * 3))
again = ok(call("reveal_exam", ex2["exam_id"], "A second answer copied from the model answer. " * 3))
assert again["answer"] == first["answer"] and ok(call("get_exam", "core"))["written"] == first["answer"], "the first answer handed in counts"
res = ok(call("submit_exam", ex2["exam_id"], {i["id"]: True for i in ex2["items"]}, "A complete answer to the capstone scenario with priorities and order." * 2, [True] * 5, True, today))
assert res["passed"] and res["code"].startswith("PXP-FND-") and res["fellow"] is None
assert T.exams.get_by_id(ex2["exam_id"])["detail"]["answer"] == first["answer"], "an answer changed after the reveal is ignored"
assert ok(call("get_exam", "core"))["state"] == "certified"
mine = call("my_credentials")
assert len(mine["items"]) == 1 and mine["fellow"]["core"] and not mine["fellow"]["have"]
pub = call("get_credential", res["code"].lower())
assert pub["found"] and pub["holder"] == "Ana" and pub["status"] == "valid" and pub["mine"] and pub["modules"]
assert "email" not in pub
as_user(None)
assert call("get_credential", res["code"])["mine"] is False
# Director of Product: Foundations + four specialist certificates
for track in ("str", "dsc", "grw"):
    Ex = M["Exams"]
    Ex.issue(ana, track, 90)
assert Ex.maybe_fellow(ana) is None, "three specialist certificates are not enough"
Ex.issue(ana, "org", 90)
assert Ex.maybe_fellow(ana) is not None and K.user_credentials(ana).get("fellow")
assert Ex.maybe_fellow(ana) is None, "only one fellowship"
# honour roll is opt-in
as_user(ana)
assert all(i["name"] != "Ana" for i in call("get_honour_roll")["items"])
me2 = ok(call("update_profile", "Ana Lima", "Backend engineer", True))["me"]
assert me2["title"] == "Backend engineer" and me2["honour_roll"]
assert any(i["name"] == "Ana" for i in call("get_honour_roll")["items"]), "holder name is kept as issued"
# admin: list and revoke
as_user(ana)
assert denied("admin_credentials")
as_user(admin)
lst = call("admin_credentials", "ana")
assert lst["total"] >= 5 and lst["items"][0]["email"] == "ana@example.com"
ok(call("admin_set_revoked", res["code"], True))
assert call("get_credential", res["code"])["status"] == "revoked"
bad(call("admin_set_revoked", "nope", True))
ok(call("admin_set_revoked", res["code"], False))
ov = call("admin_overview")
assert ov["credentials"] >= 5 and ov["attempts"] >= 6 and ov["exams"] == 2 and ov["modules_done"] == 4


# ---------------------------------------------------------------------------------- library, labs, plans
LIB = M["content_library"]
assert len(LIB.RESOURCES) >= 60 and len(LIB.RES_BY_ID) == len(LIB.RESOURCES), "resource ids are unique"
assert all(r[3] in LIB.KINDS and r[4] in ("free", "paid") and r[5].startswith("https://") for r in LIB.RESOURCES)
valid_tracks = {t["id"] for t in K.TRACKS} | {"start"}
assert all(set(r[6]) <= valid_tracks for r in LIB.RESOURCES)
for t in K.TRACKS:
    assert any(t["id"] in r[6] for r in LIB.RESOURCES), "every program has reading: " + t["id"]
as_user(None)
lib = call("get_library")
assert lib["items"] and lib["saved"] == [] and not lib["signed_in"] and len(lib["tracks"]) == 10
as_user(ana)
assert ok(call("toggle_bookmark", "inspired"))["saved"] is True
assert call("get_library")["saved"] == ["inspired"]
assert ok(call("toggle_bookmark", "inspired"))["saved"] is False
bad(call("toggle_bookmark", "nope"))
as_user(bob)
assert call("get_library")["saved"] == [], "reading lists are per person"

as_user(None)
labs = call("get_labs")
assert len(labs["labs"]) == 5 and all(x["best"] is None and x["module_title"] for x in labs["labs"])
assert ok(call("get_lab", "peek"))["lab"]["track"] == "dsc"
bad(call("get_lab", "nope"))
as_user(ana)
xp0 = ana["xp"]
r = ok(call("save_lab_run", "peek", 100, {"seq": True, "k": 60, "junk": {"nested": 1}}, today))
assert r["first"] and r["xp_gained"] == M["Labs"].LAB_XP and ana["xp"] == xp0 + M["Labs"].LAB_XP
assert T.lab_runs.search(user=ana)[0]["detail"] == {"seq": True, "k": 60}, "only simple values are kept"
assert ok(call("save_lab_run", "peek", "250"))["first"] is False
assert max(x["score"] for x in T.lab_runs.search(user=ana)) == 100, "scores are capped at 100"
bad(call("save_lab_run", "nope", 100))
bad(call("save_lab_run", "price", "lots"))
assert ok(call("get_lab", "peek"))["lab"]["best"] == 100

as_user(bob)
pl = call("get_plan")
assert pl["plan"] is None and pl["schedule"] is None and len(pl["options"]["backgrounds"]) == 4
bad(call("save_plan", "astronaut", 5, "director"))
bad(call("save_plan", "pm", 7, "director"))
bad(call("save_plan", "pm", 5, "fame"))
pl = ok(call("save_plan", "pm", 5, "director", today))
sch = pl["schedule"]
assert pl["plan"]["goal"] == "director" and sch["total_steps"] == 40 + 10 and sch["done_steps"] == 0 and sch["weeks"][0]["current"]
assert sch["weeks"][0]["steps"][0]["id"] == "core-toolkit" and sch["next"]["id"] == "core-toolkit"
assert all(w["minutes"] <= 5 * 60 or len(w["steps"]) == 1 for w in sch["weeks"]), "weeks fit the hours"
assert sch["warmup"], "warm-up resources for the background"
slow = ok(call("save_plan", "pm", 3, "director", today))["schedule"]
assert slow["total_weeks"] > sch["total_weeks"], "fewer hours = more weeks"
lead = ok(call("save_plan", "senior", 5, "lead", today))["schedule"]
order = [s["track_id"] for w in lead["weeks"] for s in w["steps"]]
assert order.index("org") < order.index("biz"), "leading an org starts with the org programs"
assert call("get_dashboard", today)["plan"]["week"]["n"] == 1
ok(call("restart_plan", today))
as_user(ana)
assert call("get_dashboard", today)["plan"] is None, "plans are per person"
bad(call("restart_plan", today), "no plan yet")
ok(call("save_plan", "adjacent", 8, "interview", today))
done_plan = call("get_plan")["schedule"]
assert done_plan["done_steps"] >= 5, "progress already made counts (4 modules + the Foundations exam)"

# ---------------------------------------------------------------------------------- Privacy & Terms
if "legal_server" in M:
    as_user(ana)
    st = call("legal_state")
    assert st["signedIn"] and st["accepted_version"] is None
    ok(call("legal_accept", st["version"], "signup"))
    assert ana["legal_source"] == "signup" and call("legal_state")["accepted_version"] == st["version"]

# ---------------------------------------------------------------------------------- readiness check: 20 statements, old results still read out of 16
CK = M["Check"]
assert len(CK.ITEM_IDS) == 20 and len(set(CK.ITEM_IDS)) == 20 and all(i in K.ITEMS for i in CK.ITEM_IDS)
assert {K.ITEMS[i]["track"] for i in CK.ITEM_IDS} == {t["id"] for t in K.TRACKS}, "two statements per program"
assert CK.band_for(19)["title"].startswith("Ready") and not CK.band_for(18)["title"].startswith("Ready")
assert CK.band_for(15, 16)["title"].startswith("Ready"), "old 16-statement results keep their band"
as_user(None)
run = call("get_check")
assert len(run["items"]) == 20 and "sound" not in run["items"][0]
for it in run["items"]:
    ok(call("reveal_check", run["run"], it["id"], K.ITEMS[it["id"]]["sound"]))
res = ok(call("save_check", run["run"]))["result"]
assert res["score"] == 20 and res["of"] == 20 and len(res["tracks"]) == 10 and res["band"]["title"].startswith("Ready")
old = T.checks.add_row(code="OLDCODE8", user=None, score=15, by_track={t["id"]: 2 for t in K.TRACKS[:8]}, missed=[],
                       created=now, is_demo=False)
oldr = ok(call("get_check_result", "OLDCODE8"))["result"]
assert oldr["of"] == 16 and len(oldr["tracks"]) == 8 and oldr["band"]["title"].startswith("Ready")
old.delete()

# ---------------------------------------------------------------------------------- model answers only after writing; names never from an email
as_user(ana)
c = ok(call("get_challenge", "ch-core-toolkit"))["challenge"]
assert "model" not in c and "rubric" not in c and c["criteria"] >= 4, "no model answer before the learner has written"
bad(call("reveal_challenge", "ch-core-toolkit", "too short"))
assert ok(call("reveal_challenge", "ch-core-toolkit", "x" * 60))["model"]
nameless = person("jane.doe@example.com")
as_user(nameless)
assert call("get_me")["name"] == "" and M["common"].name_of(nameless) == "Product Expert member"
old_cert = T.credentials.add_row(user=nameless, track="core", code="PXP-FND-2026-TESTAA", holder="Jane.doe", issued=now, score=90, revoked=False, is_demo=False)
assert call("get_credential", "PXP-FND-2026-TESTAA")["holder"] == "Product Expert member", "an old name made from an email isn't shown"
ok(call("update_profile", "Jane Doe"))
assert call("get_credential", "PXP-FND-2026-TESTAA")["holder"] == "Jane Doe" and old_cert["holder"] == "Jane.doe"
old_cert.delete()

# ---------------------------------------------------------------------------------- the Portfolio: the rules against a quarter worked out by hand
P, PF = M["Portfolio"].P, M["Portfolio"]
near = lambda a, b: abs(a - b) < 0.01
inv = P.SCN["invoice"]
yes = {"selfserve": True, "assist": False, "market": False}
r1 = P.replay({"scn": "invoice", "truth": yes, "log": [{"alloc": dict(inv["start"]), "why": ""}]})
# Debt starts at 3, so work runs at 94%. Upkeep needs 8 and has 5: debt 6. Today's product: 7 people x 0.94 = 6.58 x $14k = $92.12k won;
# lost: 4200 x (1% + 6 x 0.2%) = $92.4k. New base 4199.72. Each bet: 5 people x 0.94 = 4.7 person-quarters.
q1 = r1["quarters"][0]
assert q1["revenue"] == 4200 and near(q1["debt"], 6) and near(q1["gain"], 92.12) and near(q1["lost"], 92.4) and near(q1["base"], 4199.72)
assert near(r1["bets"]["selfserve"]["tested"], 4.7) and near(r1["bets"]["plat"]["built"], 4.7) and r1["bets"]["selfserve"]["known"] is None
# Quarter 2 by hand: 12 on self-serve (5 stayed, 7 new = 8.5) at 88% = 7.48. 2.3 finish the test, 5.18 go into building.
r2 = P.replay({"scn": "invoice", "truth": yes, "log": [{"alloc": dict(inv["start"])}, {"alloc": {"keep": 8, "core": 7, "selfserve": 12, "assist": 0, "market": 0, "plat": 5}}]})
assert r2["bets"]["selfserve"]["known"] is True and near(r2["bets"]["selfserve"]["built"], 5.18) and near(r2["quarters"][1]["lost_moving"], 5)
assert near(P.effort(3, 3, True), 1.5) and near(P.effort(3, 3, False), 3) and near(P.effort(6, 4, True), 5)
assert near(P.pay_of(inv["bets"][0], True, 6), 620 * 0.8) and near(P.pay_of(inv["bets"][0], False, 3), 62)
assert P.headcount(P.SCN["clinic"], 3) == 44 and P.headcount(P.SCN["clinic"], 4) == 36
for s in P.SCENARIOS:
    assert sum(s["start"].values()) == s["people"], s["id"]
    truth = {b["id"]: True for b in s["bets"] if b["kind"] == "bet"}
    for plan in P.PLANS:
        full = P.auto_run(s["id"], truth, plan)
        for i, e in enumerate(full["log"]):
            assert P.clean_alloc(s, i + 1, e["alloc"])[1] is None, (s["id"], plan, i)
    d = P.debrief(P.auto_run(s["id"], truth, "rule"))
    assert near(d["compare"][0]["value"], d["compare"][3]["value"]) and d["score"] == 50
    json.dumps(d)

as_user(None)
pub = call("get_portfolio")
assert len(pub["scenarios"]) == 3 and not pub["runs"]
as_user(ana)
rid = ok(call("start_portfolio", "invoice"))["id"]
got = ok(call("get_portfolio_run", rid))
assert "truth" not in json.dumps(got) and got["view"]["q"] == 1 and not got["done"]
note = "I starve the marketplace, because its chance is the lowest."
bad(call("play_quarter", rid, 1, inv["start"], "short"), "the note comes first")
bad(call("play_quarter", rid, 1, dict(inv["start"], core=40), note), "too many people")
bad(call("play_quarter", rid, 1, dict(inv["start"], core=-1), note))
bad(call("play_quarter", rid, 2, inv["start"], note), "not that quarter yet")
ok(call("play_quarter", rid, 1, inv["start"], note))
bad(call("play_quarter", rid, 1, inv["start"], note), "another tab already played it")
bad(call("rate_portfolio", rid, [True]), "not over yet")
as_user(bob)
for fn, a in (("get_portfolio_run", (rid,)), ("play_quarter", (rid, 2, inv["start"], note)), ("rate_portfolio", (rid, [])), ("delete_portfolio_run", (rid,))):
    bad(call(fn, *a), "someone else's run")
as_user(ana)
for q in range(2, 7):
    last = ok(call("play_quarter", rid, q, dict(inv["start"], **({"deal": 0} if q == 3 else {})), note))
assert last["done"] and last["debrief"]["compare"][0]["name"] == "You" and last["debrief"]["starved"][0]["more"] >= last["debrief"]["starved"][-1]["more"]
assert near(last["debrief"]["compare"][0]["value"], last["debrief"]["compare"][1]["value"]), "never moving anyone = the inherited plan"
assert ok(call("rate_portfolio", rid, [True, False, True, False], today))["xp_gained"] == 25
assert ok(call("rate_portfolio", rid, [True] * 4, today))["xp_gained"] == 0
assert ok(call("keep_portfolio", {"scn": "invoice", "truth": yes, "log": [{"alloc": inv["start"], "why": note}]}))["id"]
bad(call("keep_portfolio", {"scn": "freight", "truth": {}, "log": []}), "a paid company can't come in that way")
bad(call("keep_portfolio", {"scn": "invoice", "truth": {}, "log": [{"alloc": {"core": 99}}]}))
assert call("get_dashboard")["portfolio"]["view"]["scn"] == "invoice" and len(call("get_portfolio")["runs"]) == 2
ok(call("delete_portfolio_run", rid))

# ---------------------------------------------------------------------------------- the Story Bank
as_user(ana)
SB = M["Stories"]
bad(call("save_story", None, {"title": ""}))
st = ok(call("save_story", None, {"title": "The migration we stopped", "themes": ["stop", "nonsense"], "action": "I stopped it. We told the team.", "result": "From 9 to 2"}))["story"]
assert st["themes"] == ["stop"] and ok(call("practise_story", st["id"], [True, True, False, False], today))["score"] == 50
as_user(bob)
bad(call("save_story", st["id"], {"title": "Mine now"})); bad(call("delete_story", st["id"])); bad(call("practise_story", st["id"], []))
assert not call("get_stories")["items"]
kit = {c["text"]: c["ok"] for c in SB.S.checks({"action": "We did it and we were glad, I think.", "result": "It went well."})}
assert not any(v for t, v in kit.items() if "Even" in t or "hiring you" in t) and "Nothing" not in SB.S.markdown([st])

# ---------------------------------------------------------------------------------- Second Reader
as_user(ana)
secret = "ONLY-IN-MY-OTHER-ANSWER"
ok(call("submit_challenge", "ch-core-toolkit", "I would stop two of the five projects and say so to the board this week.", [True, False], today))
ok(call("submit_challenge", "ch-core-toolkit", secret + " " * 3 + "and some more words to make it long enough.", [True], today))
att = [a for a in ok(call("get_challenge", "ch-core-toolkit"))["attempts"] if "stop two" in a["answer"]][0]
as_user(bob)
bad(call("start_second_read", att["id"], False), "someone else's answer")
as_user(ana)
link = ok(call("start_second_read", att["id"], False))["item"]
as_user(None)
seen = ok(call("get_second_read", link["code"]))
blob = json.dumps(seen)
assert "stop two" in seen["answer"] and seen["name"] == "" and "ana@" not in blob and secret not in blob and "model" not in seen and "own" not in seen
bad(call("mark_second_read", link["code"], [True], "", "x"), "the missing part is needed")
ok(call("mark_second_read", link["code"], [True, True], "Clear choice", "No word about the customers of the two projects.", "Sam"))
as_user(ana)
bad(call("mark_second_read", link["code"], [True], "", "a long enough remark"), "not your own answer")
item = call("my_second_reads")["items"][0]
assert item["marks"][0]["reader"] == "Sam" and item["marks"][0]["points"][:2] == [True, True] and item["own"][:2] == [True, False]
assert call("get_dashboard")["second"] == 1
ok(call("set_second_read", link["code"], False))
as_user(None)
bad(call("get_second_read", link["code"]), "switched off"); bad(call("mark_second_read", link["code"], [True], "", "a long enough remark"))
as_user(bob)
bad(call("set_second_read", link["code"], True)); bad(call("delete_second_read", link["code"]))
as_user(ana)
ok(call("delete_second_read", link["code"]))
assert not len(T.reader_marks.search()) and not call("my_second_reads")["items"]

# ---------------------------------------------------------------------------------- the sale: what stays free, what early accounts keep
LT = M["Lifetime"]
_gate, _early = LT.gate_on, LT.early
LT.gate_on, LT.early = (lambda s=None: True), (lambda u: False)
late = person("late@example.com", "Late Comer")
as_user(late)
if not LT.unlocked(late, was_free=True):
    ok(call("start_portfolio", "invoice")); bad(call("start_portfolio", "clinic"), "paid company")
    for n in range(4):
        ok(call("save_story", None, {"title": "Story %d" % n}))
    bad(call("save_story", None, {"title": "Story 5"}))
    LT.early = lambda u: True
    ok(call("start_portfolio", "clinic"), "accounts from before the sale keep everything")
else:
    raise AssertionError("the gate test did not lock anything")
LT.gate_on, LT.early = _gate, _early

# ---------------------------------------------------------------------------------- Interview Day: no answers before the learner's own
as_user(ana)
lid = ok(call("start_loop", "scaleup"))["id"]
assert not {"model", "rubric"} & set(ok(call("get_loop", lid))["loop"]["rounds"][0]["challenge"])
bad(call("loop_debrief", lid), "not before the last round")
for i in range(4):
    lp = ok(call("submit_loop_round", lid, i, "" if i == 2 else "I would do the first thing first and say plainly why.", 60))["loop"]
    assert not any("model" in (r.get("challenge") or {}) for r in lp["rounds"])
deb = ok(call("loop_debrief", lid))["loop"]["rounds"]
assert [("model" in r["challenge"]) for r in deb] == [True, True, False, True], "an empty round shows no model answer"
fin = ok(call("finish_loop", lid, [[True] * 9] * 4, today))["loop"]
assert fin["rounds"][2]["score"] == 0 and "model" not in fin["rounds"][2]["challenge"]

# ---------------------------------------------------------------------------------- the case files as plain pages
CP = importlib.import_module("server_code.CasePages") if "server_code" in M["Learning"].__name__ else importlib.import_module(M["Learning"].__name__.rsplit(".", 1)[0] + ".CasePages")
for c in CP.CASES:
    h = CP.case_html(c)
    assert CP.e(c["lesson"]) in h and all(CP.e(s[1]) in h for s in c["sources"]) and "/#cases/" + c["id"] in h
assert CP.casebook_html().count("<li>") == len(CP.CASES) and "/case/sonos" in CP.seo_routes.sitemap_xml("https://x.test")

# ---------------------------------------------------------------------------------- every callable is covered by a permission check
# A callable that changes data without require_user / a C.require_* check is a security hole. List the public ones here.
PUBLIC = {"log_client_error", "session_ping", "get_me", "submit_feedback", "legal_state", "legal_accept", "get_catalog", "get_track", "get_module", "get_cases",
          "get_case", "get_honour_roll", "get_credential", "get_library", "get_labs", "get_lab",
          "get_check", "reveal_check", "save_check", "get_check_result", "get_studio_briefs", "lifetime_status", "lifetime_confirm",
          "get_portfolio", "get_second_read", "mark_second_read"}
for name, (f, need) in sorted(anvil.server.CALLABLES.items()):
    if name in PUBLIC:
        continue
    assert need, "%s is callable by anyone: add require_user=True (or list it in PUBLIC in test_server.py)" % name

print("ALL OK (%d server functions)" % len(anvil.server.CALLABLES))
