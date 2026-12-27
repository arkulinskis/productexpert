"""The Story Bank (#stories): a member's own stories for behavioural interview rounds. Private to the member: no other
page, person or admin list shows them. Rules and questions: client_code/storykit.py."""
import anvil.server
from anvil.tables import app_tables
import anvil.tables as tables

from . import common as C
from . import Learning as L
from . import Lifetime
from . import storykit as S

FREE_STORIES = 4
MAX_STORIES = 60
LOCKED = "Your bank holds %d stories for free. Lifetime access holds as many as you need; the ones you have stay yours." % FREE_STORIES


def _public(r):
    out = {"id": r.get_id(), "themes": list(r["themes"] or []), "practised": int(r["practised"] or 0), "last": C.iso(r["last_practised"]),
           "best": int(r["rated"] or 0), "updated": C.iso(r["updated"])}
    for k in S.LIMITS:
        out[k] = r[k] or ""
    return out


def _own(story_id, me):
    r = C.row_by_id(app_tables.stories, story_id)
    return r if r is not None and r["user"] == me else None


@anvil.server.callable(require_user=True)
def get_stories():
    me = C.require_user()
    rows = app_tables.stories.search(tables.order_by("created", ascending=True), user=me)
    return {"items": [_public(r) for r in rows], "free": FREE_STORIES, "unlocked": Lifetime.unlocked(me, was_free=True)}


@anvil.server.callable(require_user=True)
@tables.in_transaction
def save_story(story_id, story):
    me = C.require_user()
    if not isinstance(story, dict):
        return C.fail("That story can't be saved.")
    data: dict = {k: C.text(story.get(k), n, multiline=k != "title") for k, n in S.LIMITS.items()}
    if len(data["title"]) < 3:
        return C.fail("Give the story a short title, so you can find it in the room.")
    raw = story.get("themes")
    data["themes"] = [t for t in S.THEME if t in (raw if isinstance(raw, list) else [])]
    if story_id:
        row = _own(story_id, me)
        if row is None:
            return C.fail("That story isn't yours, or it was deleted.")
        row.update(updated=C.now(), **data)
        return C.ok(story=_public(row))
    have = len(app_tables.stories.search(user=me))
    if have >= FREE_STORIES and not Lifetime.unlocked(me, was_free=True):
        return C.fail(LOCKED)
    if have >= MAX_STORIES:
        return C.fail("You have %d stories. Five to ten that you know well serve you better: delete a few first." % MAX_STORIES)
    row = app_tables.stories.add_row(user=me, practised=0, last_practised=None, rated=0, created=C.now(), updated=C.now(), is_demo=False, **data)
    return C.ok(story=_public(row))


@anvil.server.callable(require_user=True)
@tables.in_transaction
def practise_story(story_id, points, client_day=None):
    """One spoken or written run-through, rated by the member. Nothing they said is sent."""
    me = C.require_user()
    row = _own(story_id, me)
    if row is None:
        return C.fail("That story isn't yours, or it was deleted.")
    if C.rate_limited("practise", 60, 3600):
        return C.fail("That's a lot of practice in one hour. Take a break and come back.")
    clean, pct = L.score_points(points, len(S.CRITERIA))
    row.update(practised=int(row["practised"] or 0) + 1, last_practised=C.now(), rated=max(int(row["rated"] or 0), pct))
    L.add_xp(me, 3, L.today(client_day))
    return C.ok(story=_public(row), score=pct, xp_gained=3)


@anvil.server.callable(require_user=True)
def delete_story(story_id):
    me = C.require_user()
    row = _own(story_id, me)
    if row is None:
        return C.fail("That story isn't yours, or it was deleted.")
    row.delete()
    return C.ok()
