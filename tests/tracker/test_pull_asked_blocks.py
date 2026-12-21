"""fgraph tracker pull prints each asked drift as a block of its two values, then the commands.

Run on the fake of git and the fake tracker of tests/tracker/pushed.py; no socket is opened.
"""

from dataclasses import replace
from datetime import UTC
from pathlib import Path

import pytest

from flowgraph.tracker.asked_text import block_text
from flowgraph.tracker.drift import Drift
from flowgraph.tracker.port import Seen
from tests.functional.fake_git import FakeGit
from tests.tracker.pushed import FakeTracker
from tests.tracker.test_pull_answer import EDITED, PULL, pushed, run, seen

pytestmark = pytest.mark.command

HEAD = "changed in the tracker by Ada on 2026-12-11 10:00"
KEEP = "keep the record:   fgraph tracker pull {id} --keep\n"
TAKE = "take the tracker:  fgraph tracker pull {id} --take"


def edited(**fields: str) -> tuple[Seen, ...]:
    """The counterparts of EDITED, AB#4 changed by the fields given."""
    return tuple(replace(each, **fields) if str(each.name) == "AB#4" else each for each in EDITED)


def only_ab4(**fields: str) -> tuple[Seen, ...]:
    """The counterparts of pushed, the title of AB#3 as the record has it, AB#4 changed."""
    base = seen("AB#3", "A story", "Doing")
    return (*edited(**fields)[:2], base, edited(**fields)[3])


def pull(tmp_path: Path, tracker_seen: tuple[Seen, ...], *more: str) -> str:
    """The text of one pull under ask on a pushed record, the description of S-0002 as given."""
    repo = pushed(tmp_path, None)
    return run([*PULL, *more], repo, FakeTracker(seen=tracker_seen)).out


def described(repo: FakeGit, text: str) -> None:
    """Give S-0002 the description."""
    run(["amend", "S-0002", "--description", text], repo, FakeTracker())


def test_a_title_is_a_block_exact_to_the_line(tmp_path: Path) -> None:
    out = pull(tmp_path, only_ab4(title="Later, by hand"))
    assert out == (
        f"S-0002  AB#4  title  {HEAD}\n"
        "<<<<<<< record\nLater\n=======\nLater, by hand\n>>>>>>> tracker\n"
        + KEEP.format(id="S-0002")
        + TAKE.format(id="S-0002")
        + "\n\n1 item asked: S-0002\n"
    )


def test_two_items_have_the_commands_once_each_and_the_count_line(tmp_path: Path) -> None:
    out = pull(tmp_path, EDITED)
    assert (out.count("keep the record:"), out.endswith("\n\n2 items asked: S-0001, S-0002\n")) == (
        2,
        True,
    )


def test_a_description_of_several_lines_is_whole_on_each_side(tmp_path: Path) -> None:
    repo = pushed(tmp_path, None)
    described(repo, "Lists the rows.\nOne per line.")
    html = "<p>Lists the rows.</p><p>One per line, as CSV.</p><p>Header first.</p>"
    out = run([*PULL], repo, FakeTracker(seen=only_ab4(title="Later", description=html))).out
    assert out.split(f"description  {HEAD}\n")[1].split("\n>>>>>>> tracker")[0] == (
        "<<<<<<< record\nLists the rows.\nOne per line.\n=======\n"
        "Lists the rows.\n\nOne per line, as CSV.\n\nHeader first."
    )


def test_an_empty_value_prints_no_line_between_its_markers() -> None:
    each = Drift("S-0002", "AB#4", "description", "", "text", "Ada", "", "", "text")
    assert block_text(each, UTC).splitlines()[1:] == [
        "<<<<<<< record",
        "=======",
        "text",
        ">>>>>>> tracker",
    ]


def test_a_completion_made_in_the_tracker_has_the_keep_line_alone(tmp_path: Path) -> None:
    out = pull(tmp_path, only_ab4(title="Later", state="Done"))
    assert out == (
        f"S-0002  AB#4  state  {HEAD}\n"
        "<<<<<<< record\nTo Do\n=======\nDone\n>>>>>>> tracker\n"
        + KEEP.format(id="S-0002")
        + "\n1 item asked: S-0002\n"
    )


def test_a_removal_asked_has_both_commands_and_the_note_on_the_take_line(tmp_path: Path) -> None:
    out = pull(tmp_path, only_ab4(title="Later", state="Removed"))
    assert out.splitlines()[-4:] == [
        KEEP.format(id="S-0002").strip(),
        TAKE.format(id="S-0002") + "  (removes S-0002 from the record)",
        "",
        "1 item asked: S-0002",
    ]


def test_an_item_with_a_drift_the_take_leaves_has_the_note_on_the_take_line(tmp_path: Path) -> None:
    out = pull(tmp_path, only_ab4(title="Later, by hand", state="Done"))
    assert TAKE.format(id="S-0002") + "  (leaves the state asked)\n" in out


def test_the_blocks_of_an_item_come_in_the_order_title_then_state(tmp_path: Path) -> None:
    out = pull(tmp_path, only_ab4(title="Later, by hand", state="Done"))
    fields = [line.split("  ")[2] for line in out.splitlines() if line.startswith("S-0002  ")]
    assert fields == ["title", "state"]


def test_a_pull_that_asks_nothing_prints_as_today(tmp_path: Path) -> None:
    out = pull(tmp_path, only_ab4(title="Later", description=""), "--resolution", "record")
    assert out == "the record and the tracker are in step\n"


def test_the_count_line_stands_before_the_line_of_a_counterpart_gone(tmp_path: Path) -> None:
    out = pull(
        tmp_path, tuple(each for each in only_ab4(title="Later, by hand") if each.name != "AB#3")
    )
    lines = out.splitlines()
    assert lines[-1].startswith("S-0001\t") and lines[-2] == "1 item asked: S-0002"


def test_fgraph_tracker_drift_keeps_its_tab_separated_line(tmp_path: Path) -> None:
    repo = pushed(tmp_path, None)
    out = run(["tracker", "drift"], repo, FakeTracker(seen=only_ab4(title="Later, by hand"))).out
    assert out == "S-0002\tAB#4\ttitle\tLater\tLater, by hand\tAda\t2026-12-11 10:00\n"
