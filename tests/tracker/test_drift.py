"""The drift of the counterparts from the record, pure: its rows, what was last written, seen."""

from datetime import UTC, timedelta, timezone

from flowgraph.record.config_file import TrackerName
from flowgraph.record.tracker import Tracker
from flowgraph.tracker.drift import Drift, DriftRow, Found, New, drift_text, drifts_of
from flowgraph.tracker.port import ExternalName, Seen

TRACKER = Tracker(
    TrackerName.AZURE_DEVOPS,
    {"story": "Issue"},
    {"backlog": "To Do", "in-progress": "Doing", "completed": "Done"},
    {},
    "blocked",
    "Proj",
    None,
)
NAME = ExternalName("AB#7")
ROW = DriftRow("S-0001", "AB#7", "A story", "text", "in-progress")
LAST = {"AB#7": {"title": "A story", "state": "Doing"}}


def seen(
    title: str = "A story",
    state: str = "Doing",
    description: str = "<div>text</div>",
    name: ExternalName = NAME,
    tags: str = "story",
) -> Seen:
    """What the tracker holds of a counterpart, changed by Ada."""
    return Seen(
        name, "Issue", title, description, state, tags, "Proj", "Ada", "2026-12-11T10:00:00Z"
    )


def found(
    row: DriftRow = ROW,
    last: dict[str, dict[str, str]] | None = None,
    *seen_now: Seen,
) -> tuple[Found, ...]:
    """The drifts of one row, what was last written and what is seen."""
    return drifts_of([row], LAST if last is None else last, seen_now or (seen(),), TRACKER)


def drifted(
    row: DriftRow = ROW,
    last: dict[str, dict[str, str]] | None = None,
    *seen_now: Seen,
) -> tuple[Drift, ...]:
    """The drifts of one row, the new items left out, as drift_text takes them."""
    return tuple(each for each in found(row, last, *seen_now) if isinstance(each, Drift))


def test_a_title_edited_in_the_tracker_is_a_drift() -> None:
    assert found(ROW, None, seen("Edited")) == (
        Drift("S-0001", "AB#7", "title", "A story", "Edited", "Ada", "2026-12-11T10:00:00Z"),
    )


def test_a_state_moved_in_the_tracker_is_a_drift_in_its_mapped_value() -> None:
    assert found(ROW, None, seen(state="To Do")) == (
        Drift("S-0001", "AB#7", "state", "Doing", "To Do", "Ada", "2026-12-11T10:00:00Z"),
    )


def test_a_description_edited_in_the_tracker_is_a_drift() -> None:
    drifted = found(ROW, None, seen(description="<p>other &amp; more</p>"))
    assert [
        (each.field, each.record, each.tracker) for each in drifted if isinstance(each, Drift)
    ] == [("description", "text", "other & more")]


def test_a_description_that_differs_in_markup_alone_is_no_drift() -> None:
    assert found(ROW, None, seen(description="<p>text</p>\n")) == ()


def test_a_list_in_the_tracker_and_the_same_list_in_the_record_is_no_drift() -> None:
    listed = DriftRow("S-0001", "AB#7", "A story", "- one\n- two", "in-progress")
    assert found(listed, None, seen(description="<ul><li>one</li><li>two</li></ul>")) == ()


def test_a_description_equal_to_the_one_last_written_is_no_drift() -> None:
    amended = DriftRow("S-0001", "AB#7", "A story", "amended", "in-progress")
    written = {"AB#7": {**LAST["AB#7"], "description": "text"}}
    assert found(amended, written, seen()) == ()


def test_a_tracker_value_equal_to_the_last_written_is_no_drift() -> None:
    moved = DriftRow("S-0001", "AB#7", "A story", "text", "completed")
    assert found(moved, None, seen(state="Doing")) == ()


def test_a_record_title_amended_after_the_push_is_no_drift() -> None:
    amended = DriftRow("S-0001", "AB#7", "Amended", "text", "in-progress")
    assert found(amended, None, seen("A story")) == ()


def test_a_counterpart_with_no_title_kept_is_compared_with_the_record() -> None:
    drifted = found(ROW, {}, seen("Edited"))
    assert [each.field for each in drifted if isinstance(each, Drift)] == ["title"]


def test_a_counterpart_no_item_names_is_new() -> None:
    other = seen(name=ExternalName("AB#9"), title="By hand", tags="x; fgraph")
    assert found(ROW, None, seen(), other) == (
        New("AB#9", "By hand", "Issue", "x; fgraph", "<div>text</div>"),
    )


def test_an_item_of_the_tracker_with_no_tag_new_is_not_new() -> None:
    other = seen(name=ExternalName("AB#9"), title="By hand", tags="")
    assert found(ROW, None, seen(), other) == ()


def test_nothing_changed_says_they_are_in_step() -> None:
    assert drift_text(drifted(), UTC) == "the record and the tracker are in step\n"


def test_a_drift_is_a_tab_separated_line_in_the_zone() -> None:
    line = drift_text(drifted(ROW, None, seen("Edited")), timezone(timedelta(hours=2)))
    assert line == "S-0001\tAB#7\ttitle\tA story\tEdited\tAda\t2026-12-11 12:00\n"
