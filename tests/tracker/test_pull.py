"""The pull of the text drifts, pure: each item's title and description taken, put back or asked."""

from datetime import UTC

import pytest

from flowgraph.record.config_file import Resolution, TrackerName
from flowgraph.record.tracker import Tracker
from flowgraph.tracker.drift import Drift, DriftRow, drifts_of
from flowgraph.tracker.port import ExternalName, Seen
from flowgraph.tracker.pull import Pulled, PutBack, Taken, pull_text, pulled

pytestmark = pytest.mark.model

TRACKER = Tracker(
    TrackerName.AZURE_DEVOPS,
    {"story": "Issue"},
    {"backlog": "To Do", "in-progress": "Doing", "completed": "Done"},
    {},
    "blocked",
    "Proj",
    None,
)
AT = "2026-12-11T10:00:00Z"
ROW = DriftRow("S-0001", "AB#7", "A story", "text", "in-progress")
LAST = {"AB#7": {"title": "A story", "state": "Doing"}}


def seen(
    title: str = "Edited", description: str = "<div>other</div>", state: str = "Doing"
) -> Seen:
    """What the tracker holds of AB#7, changed by Ada."""
    return Seen(ExternalName("AB#7"), "Issue", title, description, state, "", "Proj", "Ada", AT)


def pull(resolution: Resolution, row: DriftRow = ROW, now: Seen | None = None) -> Pulled:
    """The pull of one row against what the tracker holds now, under the resolution."""
    held = (seen() if now is None else now,)
    return pulled(drifts_of([row], LAST, held, TRACKER), [row], held, resolution)


def test_under_tracker_the_item_takes_the_title_and_the_description() -> None:
    assert pull(Resolution.TRACKER) == Pulled(
        (Taken("S-0001", "AB#7", ("title", "description"), "Edited", "other", "Ada", AT),),
        (),
        (),
    )


def test_under_record_the_counterpart_is_put_back_to_the_item() -> None:
    assert pull(Resolution.RECORD) == Pulled(
        (), (PutBack("S-0001", "AB#7", ("title", "description"), "A story", "text"),), ()
    )


def test_under_ask_each_drift_is_asked() -> None:
    assert pull(Resolution.ASK) == Pulled(
        (),
        (),
        (
            Drift("S-0001", "AB#7", "title", "A story", "Edited", "Ada", AT),
            Drift("S-0001", "AB#7", "description", "text", "other", "Ada", AT),
        ),
    )


@pytest.mark.parametrize("bucket", ["completed", "removed"])
def test_under_tracker_a_completed_or_removed_item_is_asked(bucket: str) -> None:
    closed = DriftRow("S-0001", "AB#7", "A story", "text", bucket)
    assert [each.field for each in pull(Resolution.TRACKER, closed).asked] == [
        "title",
        "description",
    ]


def test_a_title_edited_alone_keeps_the_description_of_the_item() -> None:
    assert pull(Resolution.TRACKER, ROW, seen(description="text")).taken == (
        Taken("S-0001", "AB#7", ("title",), "Edited", "text", "Ada", AT),
    )


def test_a_state_drift_is_left_to_the_drift() -> None:
    assert pull(Resolution.TRACKER, ROW, seen("A story", "text", "To Do")) == Pulled((), (), ())


def test_a_taken_and_a_put_back_item_are_one_line_each_with_the_fields() -> None:
    both = Pulled(
        (Taken("S-0001", "AB#7", ("title", "description"), "Edited", "other", "Ada", AT),),
        (PutBack("S-0002", "AB#8", ("title",), "A bug", "text"),),
        (),
    )
    assert pull_text(both, UTC) == (
        "S-0001\tAB#7\ttaken\ttitle, description\nS-0002\tAB#8\tput back\ttitle\n"
    )


def test_an_asked_drift_is_its_drift_line() -> None:
    assert pull_text(pull(Resolution.ASK, ROW, seen(description="text")), UTC) == (
        "S-0001  AB#7  title  changed in the tracker by Ada on 2026-12-11 10:00\n"
        "<<<<<<< record\nA story\n=======\nEdited\n>>>>>>> tracker\n"
        "keep the record:   fgraph tracker pull S-0001 --keep\n"
        "take the tracker:  fgraph tracker pull S-0001 --take\n"
        "\n1 item asked: S-0001\n"
    )


def test_none_says_the_record_and_the_tracker_are_in_step() -> None:
    assert pull_text(Pulled((), (), ()), UTC) == "the record and the tracker are in step\n"
