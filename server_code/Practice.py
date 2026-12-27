"""The Practice page (#practice): which tools have something waiting. Small counts for the member, nothing about anyone else."""
import anvil.server

from . import common as C
from . import Decisions
from . import Learning as L
from . import ManagerNotes
from . import Reviews
from . import SecondReader
from . import Teardowns


@anvil.server.callable
def get_practice(client_day=None):
    me = C.me()
    now = Teardowns.published()[:1]
    out = {"signed_in": me is not None, "teardown": Teardowns._brief(now[0]) if now else None, "notes": ManagerNotes.any_published(), "review": bool(Reviews.offer()["on"]), "due": None, "marks": 0}
    if me is not None:
        out["due"] = Decisions.due_brief(me, L.today(client_day))
        out["marks"] = SecondReader.new_marks(me) or 0
    return out
