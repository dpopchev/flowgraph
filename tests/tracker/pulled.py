"""The shared setup of the tracker pull tests: the in-step text and a counterpart made by hand.

The counterpart is the one the fake of the port of the tracker, tests/tracker/pushed.py, serves; no
socket is opened.
"""

from flowgraph.tracker.port import ExternalName, Seen
from tests.tracker.moved import WHEN

IN_STEP = "the record and the tracker are in step\n"


def made(tags: str = "fgraph; story", state: str = "To Do") -> Seen:
    """A counterpart made by hand in the tracker, type Issue, last changed by Ada."""
    return Seen(
        ExternalName("AB#9"),
        "Issue",
        "Made by hand",
        "<div>what it is</div>",
        state,
        tags,
        "Proj",
        "Ada",
        WHEN,
    )
