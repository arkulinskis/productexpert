"""The Interview room (#room): one question at a time on strategy, people and conflict, with what the panel listens for
shown only after an answer. The questions live in content_room.py (server only). A guest can practise; nothing they say or
write is kept. A member's answers are private: no other page, person or admin list shows them. No AI and no hidden score:
the member ticks what they said."""
import anvil.server
from anvil.tables import app_tables
import anvil.tables as tables

from . import common as C
from . import Curriculum as K
from . import Learning as L
from . import content_room as Q
from . import storykit as S

XP_ANSWER = 5
MAX_ANSWERS = 500
MAX_TEXT = 6000
MAX_SECONDS = 1800
LAST = 5          # an area's figure is the average of its last five answers


def _module(mid):
    m = K.MODULES[mid]
    return {"id": mid, "title": m["title"], "track": K.TRACK_BY_ID[m["track"]]["title"]}


def _question(q, times=0):
    return {"id": q["id"], "area": q["area"], "ask": q["ask"], "theme": q["theme"], "times": times}


def _full(q):
    return {"id": q["id"], "ask": q["ask"], "area": q["area"], "really": q["really"], "listen": list(q["listen"]), "flags": list(q["flags"]), "then": q["then"], "module": _module(q["module"])}


def _row(r, full=False):
    q: dict = Q.QUESTION.get(r["question"]) or {}
    out = {"id": r.get_id(), "question": r["question"], "ask": q.get("ask", "A question we no longer ask"), "area": q.get("area", ""), "score": int(r["score"] or 0), "spoken": bool(r["spoken"]),
           "seconds": int(r["seconds"] or 0), "created": C.iso(r["created"])}
    if full:
        out.update(answer=r["answer"] or "", points=list(r["points"] or []), told=_full(q) if q else None)
    return out


def areas_of(rows):
    """[{id, name, line, total, n, avg, module}]; rows newest first. The module belongs to the weakest of the last answers."""
    out = []
    for aid, name, line in Q.AREAS:
        mine = [r for r in rows if r["question"] in Q.QUESTION and Q.QUESTION[r["question"]]["area"] == aid][:LAST]
        avg = int(round(sum(int(r["score"] or 0) for r in mine) / float(len(mine)))) if mine else None
        low = min(mine, key=lambda r: int(r["score"] or 0)) if mine else None
        out.append({"id": aid, "name": name, "line": line, "total": len([q for q in Q.QUESTIONS if q["area"] == aid]), "n": len(mine), "avg": avg,
                    "module": _module(Q.QUESTION[low["question"]]["module"]) if low is not None else None})
    return out


@anvil.server.callable
def get_room():
    """The questions, and for a member: how often each was answered, their answers, and which question types no story covers."""
    me = C.me()
    rows = list(app_tables.room_answers.search(tables.order_by("created", ascending=False), user=me)) if me is not None else []
    times: dict = {}
    for r in rows:
        times[r["question"]] = times.get(r["question"], 0) + 1
    stories = [{"title": s["title"], "themes": list(s["themes"] or [])} for s in app_tables.stories.search(user=me)] if me is not None else []
    covered = {t for s in stories for t in s["themes"]}
    asked = {q["theme"] for q in Q.QUESTIONS}
    gaps = [dict(S.THEME[t[0]], questions=len([q for q in Q.QUESTIONS if q["theme"] == t[0]])) for t in S.THEMES if t[0] in asked and t[0] not in covered] if me is not None else []
    return {"signed_in": me is not None, "areas": areas_of(rows), "questions": [_question(q, times.get(q["id"], 0)) for q in Q.QUESTIONS],
            "stories": stories, "gaps": gaps, "answers": [_row(r) for r in rows[:30]], "source": Q.SOURCE}


@anvil.server.callable
def reveal_room(question, answer, seconds):
    """What the panel listens for, once the person has answered: 40 characters written, or 20 seconds spoken. Nothing is kept."""
    q = Q.QUESTION.get(question) if isinstance(question, str) else None
    if q is None:
        return C.fail("That question doesn't exist.")
    try:
        spoke = float(seconds or 0) >= 20
    except (TypeError, ValueError):
        spoke = False
    if len(C.text(answer, 100, multiline=True)) < 40 and not spoke:
        return C.fail("Answer first: two or three sentences, or twenty seconds aloud. Reading what they listen for is easy; the answer is the practice.")
    if C.rate_limited("room_reveal", 60, 3600):
        return C.fail("That's a lot of questions in one hour. Take a break and come back.")
    return C.ok(told=_full(q))


@anvil.server.callable(require_user=True)
@tables.in_transaction
def save_room_answer(question, answer, spoken, seconds, points, client_day=None):
    me = C.require_user()
    q = Q.QUESTION.get(question) if isinstance(question, str) else None
    if q is None:
        return C.fail("That question doesn't exist.")
    if C.rate_limited("room_save", 60, 3600):
        return C.fail("That's a lot of answers in one hour. Take a break and come back.")
    try:
        secs = max(0, min(MAX_SECONDS, int(seconds or 0)))
    except (TypeError, ValueError, OverflowError):
        secs = 0
    text = C.text(answer, MAX_TEXT, multiline=True)
    if len(text) < 40 and secs < 20:
        return C.fail("There is no answer to save yet.")
    if len(app_tables.room_answers.search(user=me)) >= MAX_ANSWERS:
        return C.fail("You have %d saved answers. Delete a few first." % MAX_ANSWERS)
    clean, pct = L.score_points(points, len(q["listen"]))
    row = app_tables.room_answers.add_row(user=me, question=str(q["id"]), answer=text, spoken=bool(spoken), seconds=secs, story=None, points=clean, score=pct, created=C.now(), is_demo=False)
    L.add_xp(me, XP_ANSWER, L.today(client_day))
    return C.ok(answer=_row(row), xp_gained=XP_ANSWER)


def _own(answer_id, me):
    r = C.row_by_id(app_tables.room_answers, answer_id)
    return r if r is not None and r["user"] == me else None


@anvil.server.callable(require_user=True)
def get_room_answer(answer_id):
    row = _own(answer_id, C.require_user())
    return C.ok(answer=_row(row, full=True)) if row is not None else C.fail("That answer isn't yours, or it was deleted.")


@anvil.server.callable(require_user=True)
def delete_room_answer(answer_id):
    row = _own(answer_id, C.require_user())
    if row is None:
        return C.fail("That answer isn't yours, or it was deleted.")
    row.delete()
    return C.ok()
