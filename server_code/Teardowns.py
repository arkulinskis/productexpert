"""The weekly teardown (#teardown): one public decision, a question, and what members think. Written ahead in
content_teardowns.py and shown by date; nothing is published early, here or on the plain pages (/teardown, /teardown/<id>).

Comments: members only (a guest sees how many there are), under the name the member typed, never their address. Anyone can
report one; three different people hide it until an admin has looked. The admin keeps or removes it. The author can always
delete their own.
"""
import datetime as dt

import anvil.server
from anvil.tables import app_tables
import anvil.tables as tables

from . import CasePages as P
from . import common as C
from . import Curriculum as K
from . import Learning as L
from . import seo_routes
from .content_teardowns import CHECKED, TEARDOWN, TEARDOWNS

HIDE_AT = 3
MAX_EACH = 5       # comments a member can have under one teardown
LIMIT = 1200
SHOWN = ("ok", "kept")
REASONS = ("rude", "private", "wrong", "advert")


def published(day=None):
    """Newest first. A teardown appears on its Monday (UTC)."""
    day = day or C.now().date()
    return [t for t in reversed(TEARDOWNS) if dt.date.fromisoformat(str(t["start"])) <= day]


def _get(tid):
    t = TEARDOWN.get(tid) if isinstance(tid, str) else None
    return t if t is not None and t in published() else None


def _brief(t):
    return {k: t[k] for k in ("id", "company", "when", "title", "line", "start")}


def _comment(r, me):
    u = C.live_user(r["user"])
    return {"id": r.get_id(), "name": C.name_of(u), "text": r["text"], "created": C.iso(r["created"]), "mine": u is not None and u == me}


@anvil.server.callable
def get_teardown(teardown_id=None):
    """One teardown (the current one without an id), the earlier ones, and the comments for members."""
    out = published()
    t = _get(teardown_id) if teardown_id else (out[0] if out else None)
    if t is None:
        return C.fail("There is no teardown with that name yet.")
    me = C.me()
    rows = [r for r in app_tables.teardown_comments.search(tables.order_by("created", ascending=True), teardown=t["id"]) if r["status"] in SHOWN]
    m = K.MODULES[t["module"]]
    return C.ok(teardown=dict(t, checked=CHECKED, module={"id": t["module"], "title": m["title"], "track": K.TRACK_BY_ID[m["track"]]["title"]}), others=[_brief(x) for x in out if x is not t], now=t is out[0],
                signed_in=me is not None, name=C.name_of(me) if me is not None else "", count=len(rows), comments=[_comment(r, me) for r in rows[:200]] if me is not None else [])


@anvil.server.callable(require_user=True)
@tables.in_transaction
def add_comment(teardown_id, text, client_day=None):
    me = C.require_user()
    if _get(teardown_id) is None:
        return C.fail("There is no teardown with that name.")
    words = C.text(text, LIMIT, multiline=True)
    if len(words) < 20:
        return C.fail("Say a little more: one full sentence.")
    if "http" in words.lower() or "www." in words.lower():
        return C.fail("Comments can't hold links. Say it in your own words.")
    mine = app_tables.teardown_comments.search(user=me, teardown=teardown_id)
    if len(mine) >= MAX_EACH:
        return C.fail("You have %d comments here already. Delete one first." % MAX_EACH)
    if [r for r in mine if r["text"] == words]:
        return C.fail("You have said that already.")
    if C.rate_limited("comment", 12, 3600):
        return C.fail("That's a lot of comments in one hour. Come back later.")
    row = app_tables.teardown_comments.add_row(user=me, teardown=teardown_id, text=words, status="ok", checked=None, created=C.now())
    L.add_xp(me, 2, L.today(client_day))
    return C.ok(comment=_comment(row, me))


@anvil.server.callable(require_user=True)
@tables.in_transaction
def delete_comment(comment_id):
    me = C.require_user()
    row = C.row_by_id(app_tables.teardown_comments, comment_id)
    if row is None or row["user"] != me:
        return C.fail("That comment isn't yours, or it was deleted.")
    _drop(row)
    return C.ok()


def _drop(row):
    for rep in list(app_tables.comment_reports.search(comment=row)):
        rep.delete()
    row.delete()


@anvil.server.callable(require_user=True)
@tables.in_transaction
def report_comment(comment_id, reason):
    me = C.require_user()
    row = C.row_by_id(app_tables.teardown_comments, comment_id)
    if row is None or row["status"] not in SHOWN:
        return C.fail("That comment is gone already.")
    if row["user"] == me:
        return C.fail("That is your own comment. You can delete it.")
    if reason not in REASONS:
        return C.fail("Pick what is wrong with it.")
    if app_tables.comment_reports.get(comment=row, user=me) is not None:
        return C.ok(hidden=False, already=True)
    if C.rate_limited("report", 20, 3600):
        return C.fail("That's a lot of reports in one hour. Come back later.")
    app_tables.comment_reports.add_row(comment=row, user=me, reason=reason, created=C.now())
    hide = row["status"] == "ok" and len(app_tables.comment_reports.search(comment=row)) >= HIDE_AT
    row["status"] = "hidden" if hide else row["status"]   # always written: two reports at once queue up here
    return C.ok(hidden=hide, already=False)


# --------------------------------------------------------------------------------------------------------------- admin
@anvil.server.callable(require_user=True)
def admin_comments():
    C.require_admin()
    out = []
    for r in app_tables.teardown_comments.search(tables.order_by("created", ascending=False)):
        reports = [x["reason"] for x in app_tables.comment_reports.search(comment=r)]
        if r["status"] == "hidden" or (reports and r["status"] != "kept") or len(out) < 40:
            t: dict = TEARDOWN.get(r["teardown"]) or {}
            out.append({"id": r.get_id(), "text": r["text"], "status": r["status"], "name": C.name_of(C.live_user(r["user"])), "teardown": t.get("title", r["teardown"]), "created": C.iso(r["created"]), "reports": reports})
        if len(out) >= 300:
            break
    out.sort(key=lambda c: (0 if c["status"] == "hidden" else 1 if c["reports"] and c["status"] == "ok" else 2))
    last = TEARDOWNS[-1]["start"]
    return {"items": out, "last": last, "waiting": len([c for c in out if c["status"] == "hidden" or (c["reports"] and c["status"] == "ok")])}


@anvil.server.callable(require_user=True)
@tables.in_transaction
def admin_judge_comment(comment_id, keep):
    C.require_admin()
    row = C.row_by_id(app_tables.teardown_comments, comment_id)
    if row is None:
        return C.fail("That comment is gone already.")
    if keep is True:
        row.update(status="kept", checked=C.now())
    else:
        _drop(row)
    return C.ok()


# ------------------------------------------------------------------------------------ plain pages, for readers without the app
def index_html():
    o, e = seo_routes.origin(), P.e
    items = published()
    rows = "".join('<li><a href="/teardown/%s">%s: %s</a><p>%s</p></li>' % (e(t["id"]), e(t["company"]), e(t["title"]), e(t["line"])) for t in items)
    data = {"@context": "https://schema.org", "@type": "ItemList", "name": "Weekly product teardown", "itemListElement": [
        {"@type": "ListItem", "position": i + 1, "name": "%s: %s" % (t["company"], t["title"]), "url": "%s/teardown/%s" % (o, t["id"])} for i, t in enumerate(items)]}
    return P.page("/teardown", "Weekly product teardown | Product Expert", "One public product decision a week, with its sources and a question for product leaders.",
                  '<h1>One decision a week</h1><p>A public product decision, told from its sources, with what it gave, what it cost, and a question to argue about.</p><ul>%s</ul>' % rows, data)


def teardown_html(t):
    o, e = seo_routes.origin(), P.e
    body = ('<h1>%s</h1><p class="where">%s, %s</p>%s<h2>What it gave</h2><p>%s</p><h2>What it cost</h2><p>%s</p><h2>Things to ask</h2><ul>%s</ul><h2>The question</h2><p class="lesson">%s</p>'
            '<p><a class="go" href="/#teardown/%s">Read what others think</a></p><h2>Sources</h2><ul class="src">%s</ul><p class="where">Opened on %s. What it gave and what it cost is our reading, for teaching; the company may see it differently.</p>'
            '<nav><a href="/teardown">All teardowns</a></nav>') % (
        e(t["title"]), e(t["company"]), e(t["when"]), "".join("<p>%s</p>" % e(p) for p in t["what"]), e(t["gain"]), e(t["cost"]), "".join("<li>%s</li>" % e(x) for x in t["look"]), e(t["ask"]), e(t["id"]),
        "".join('<li><a href="%s" rel="noopener">%s</a></li>' % (e(s[1]), e(s[0])) for s in t["sources"]), e(CHECKED))
    data = {"@context": "https://schema.org", "@type": "Article", "headline": "%s: %s" % (t["company"], t["title"]), "description": t["line"], "datePublished": t["start"], "url": "%s/teardown/%s" % (o, t["id"]),
            "publisher": {"@type": "Organization", "name": "Product Expert", "url": o}, "citation": [s[1] for s in t["sources"]]}
    return P.page("/teardown/" + t["id"], "%s: %s | Product Expert" % (t["company"], t["title"]), t["line"], body, data)


def add_to_sitemap():
    """Only what is out. Runs whenever the server starts, and before each plain page, so a new Monday joins by itself."""
    seo: dict = seo_routes.SEO
    extra = seo.setdefault("sitemap_extra", [])
    for path in ["/teardown"] + ["/teardown/" + t["id"] for t in published()]:
        if path not in extra:
            extra.append(path)


add_to_sitemap()

if seo_routes.ROUTE:
    @seo_routes.ROUTE("/teardown")
    def teardown_index_route(**params):
        add_to_sitemap()
        return P._html(index_html())

    @seo_routes.ROUTE("/teardown/:teardown_id")
    def teardown_route(teardown_id, **params):
        t = _get(teardown_id)
        if t is None:
            return P._html(P.page("/teardown", "Not found | Product Expert", "There is no such teardown.", '<h1>No such teardown</h1><p><a href="/teardown">All teardowns</a></p>', {}), 404)
        return P._html(teardown_html(t))
