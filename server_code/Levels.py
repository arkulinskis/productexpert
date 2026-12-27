"""The level gap map (#level): the member's eight answers beside a director's scope, and three modules to do first. The
comparison is client_code/levelkit.py, in the browser. Only a member who asks for it has the answers kept, for themselves."""
import anvil.server
from anvil.tables import app_tables
import anvil.tables as tables

from . import common as C
from . import Curriculum as K
from . import levelkit as V

MAX_MAPS = 40


def _missed_tracks(me):
    for row in app_tables.checks.search(tables.order_by("created", ascending=False), user=me):
        return [t for t, n in dict(row["by_track"] or {}).items() if int(n or 0) < 2]
    return []


@anvil.server.callable
def get_level():
    me = C.me()
    mods = {}
    for s in V.SIDES:
        for mid in s["modules"]:
            m = K.MODULES[mid]
            mods[mid] = {"id": mid, "title": m["title"], "track": K.TRACK_BY_ID[m["track"]]["title"], "minutes": m.get("minutes")}
    out = {"signed_in": me is not None, "modules": mods, "done": [], "missed": [], "maps": []}
    if me is not None:
        out["done"] = [m for m, p in K.user_progress(me).items() if p["completed_at"]]
        out["missed"] = _missed_tracks(me)
        out["maps"] = [{"id": r.get_id(), "answers": dict(r["answers"] or {}), "created": C.iso(r["created"])}
                       for r in app_tables.level_maps.search(tables.order_by("created", ascending=False), user=me)][:10]
    return out


@anvil.server.callable(require_user=True)
@tables.in_transaction
def save_level(answers):
    me = C.require_user()
    clean = V.clean(answers)
    if len(clean) != len(V.SIDES):
        return C.fail("Answer all eight first.")
    if C.rate_limited("level_save", 20, 3600):
        return C.fail("That's a lot of maps in one hour. Come back later.")
    rows = list(app_tables.level_maps.search(user=me))
    if len(rows) >= MAX_MAPS:
        return C.fail("You have %d saved maps. Delete a few first." % MAX_MAPS)
    row = app_tables.level_maps.add_row(user=me, answers=clean, created=C.now(), is_demo=False)
    return C.ok(id=row.get_id(), created=C.iso(row["created"]))


@anvil.server.callable(require_user=True)
def delete_level(map_id):
    me = C.require_user()
    r = C.row_by_id(app_tables.level_maps, map_id)
    if r is None or r["user"] != me:
        return C.fail("That map isn't yours, or it was deleted.")
    r.delete()
    return C.ok()
