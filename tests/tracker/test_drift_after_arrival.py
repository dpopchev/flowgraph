"""The drift names no state a move of the record sent since the last write (B-0212)."""

from flowgraph.record.config_file import TrackerName
from flowgraph.record.tracker import Tracker
from flowgraph.tracker.drift import Drift, DriftRow, drifts_of
from flowgraph.tracker.port import ExternalName, Seen

TRACKER = Tracker(
    TrackerName.AZURE_DEVOPS,
    {"story": "Issue"},
    {"backlog": "To Do", "in-progress": "Doing", "completed": "Done", "removed": "Removed"},
    {},
    "blocked",
    "Proj",
    None,
)
NAME = ExternalName("AB#7")
DONE = DriftRow("S-0001", "AB#7", "A story", "text", "completed")


def drifts(state: str, written: str, row: DriftRow = DONE) -> tuple[object, ...]:
    """The drifts of one row, written as its last state, the tracker holding state."""
    seen = Seen(
        NAME, "Issue", "A story", "<div>text</div>", state, "story", "Proj", "Ada", "2026-12-11"
    )
    last = {"AB#7": {"title": "A story", "state": written}}
    return drifts_of([row], last, [seen], TRACKER)


def test_doing_after_to_do_written_is_no_drift() -> None:
    assert drifts("Doing", "To Do") == ()


def test_doing_after_done_written_is_a_drift() -> None:
    assert drifts("Doing", "Done") == (
        Drift("S-0001", "AB#7", "state", "Done", "Doing", "Ada", "2026-12-11"),
    )


def test_removed_after_to_do_written_is_a_drift() -> None:
    assert drifts("Removed", "To Do") == (
        Drift("S-0001", "AB#7", "state", "Done", "Removed", "Ada", "2026-12-11"),
    )


def test_doing_after_to_do_written_is_no_drift_of_a_removed_item() -> None:
    assert drifts("Doing", "To Do", DriftRow("S-0001", "AB#7", "A story", "text", "removed")) == ()


def test_done_seen_of_a_started_item_is_a_drift() -> None:
    row = DriftRow("S-0001", "AB#7", "A story", "text", "in-progress")
    assert drifts("Done", "To Do", row) == (
        Drift("S-0001", "AB#7", "state", "Doing", "Done", "Ada", "2026-12-11"),
    )
