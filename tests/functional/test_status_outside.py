"""The criterion of S-0363: a record with 1 started work item whose last fgraph tracker pull read
7 outside items in progress. fgraph status lists, after In Progress (1/3), the block Outside in
progress (7) with the age of that pull, 5 lines and the line for 2 more, and one frame of fgraph
watch the same; neither calls the tracker.

Run end to end on the fake of git and the fake of the port of the tracker, the Given built by the
pull itself.
"""

import json
from datetime import timedelta
from pathlib import Path

import pytest

from flowgraph.cli import read_config
from flowgraph.tracker.port import Port, TrackerAccess
from tests.functional.command import Outcome, fgraph_on_fake
from tests.functional.fake_git import FakeGit
from tests.tracker.moved import now, pull, pushed
from tests.tracker.outside_items import outside_seven
from tests.tracker.pushed import AT, FakeTracker
from tests.tracker.started import run, worktree

pytestmark = pytest.mark.functional

THREE_HOURS_LATER = AT + timedelta(hours=3, minutes=20)
BLOCK = (
    "Outside in progress (7), seen 3h ago\n"
    "  AB#10  Impediment  Doing  Outside work 10  Ada\n"
    "  AB#11  Impediment  Doing  Outside work 11  Ada\n"
    "  AB#12  Impediment  Doing  Outside work 12  Ada\n"
    "  AB#13  Impediment  Doing  Outside work 13  Ada\n"
    "  AB#14  Impediment  Doing  Outside work 14  Ada\n"
    "  ... 2 more\n"
)
IN_PROGRESS = "In Progress (1/3)\n  F-0001  0/1 W  A feature\n    S-0001  0/1 T  0d  first\n"


def no_call(access: TrackerAccess) -> Port:
    """The port of a tracker that fails on any call: opening it is a failure of the test."""
    raise AssertionError("fgraph status called the tracker")


@pytest.fixture
def repo(tmp_path: Path) -> FakeGit:
    """The record with S-0001 started, its last pull having read 7 outside items in progress."""
    held = pushed(tmp_path)
    assert pull(held, FakeTracker(seen=(*now(), *outside_seven()))).status == 0
    return held


def later(repo: FakeGit, *argv: str, cwd: Path | None = None, rows: int | None = None) -> Outcome:
    """Run the command 3 hours and 20 minutes after the pull, on no terminal, the tracker one
    that fails on any call."""
    return fgraph_on_fake(
        list(argv),
        cwd or repo.checkout,
        repo,
        THREE_HOURS_LATER,
        load_config=read_config,
        open_tracker=no_call,
        width=lambda: None if rows is None else 100,
        height=lambda: rows,
        wait=lambda seconds: None,
    )


def test_status_lists_the_block_after_in_progress_with_5_lines_and_the_rest(repo: FakeGit) -> None:
    out = later(repo, "status").out
    assert f"{IN_PROGRESS}{BLOCK}Completed (0)\n" in out


def test_status_makes_no_call_to_the_tracker(repo: FakeGit) -> None:
    assert later(repo, "status").status == 0


def test_one_frame_of_watch_lists_the_same_block_after_in_progress(repo: FakeGit) -> None:
    out = later(repo, "watch", "--count", "1").out
    assert f"{IN_PROGRESS}{BLOCK}Completed (0)\n" in out


def test_a_frame_counts_the_block_in_its_height(repo: FakeGit) -> None:
    out = later(repo, "watch", "--count", "1", rows=12).out
    assert "Outside in progress (7)" in out
    assert "more lines" in out


def test_all_lists_every_outside_item(repo: FakeGit) -> None:
    out = later(repo, "status", "--all").out
    assert (out.count("  Impediment  "), "... 2 more" in out) == (7, False)


def test_the_key_status_outside_sets_the_lines(repo: FakeGit) -> None:
    assert (
        run(["config", "set", "status.outside", "2"], repo.checkout, repo, FakeTracker()).status
        == 0
    )
    out = later(repo, "status").out
    assert (out.count("  Impediment  "), "  ... 5 more\n" in out) == (2, True)


def test_the_short_text_is_the_text(repo: FakeGit) -> None:
    assert later(repo, "status", "--short").out == later(repo, "status").out


def test_the_board_lists_no_outside_item(repo: FakeGit) -> None:
    assert "Outside" not in later(repo, "status", "--board").out


def test_the_json_holds_the_time_the_count_and_every_item_under_outside(repo: FakeGit) -> None:
    held = json.loads(later(repo, "status", "--format", "json").out)["outside"]
    assert (held["seen_at"], held["count"], len(held["items"])) == (AT.isoformat(), 7, 7)


def test_the_short_json_lists_the_first_5_and_counts_all(repo: FakeGit) -> None:
    held = json.loads(later(repo, "status", "--format", "json", "--short").out)["outside"]
    assert (held["count"], len(held["items"])) == (7, 5)


def test_in_a_worktree_of_a_work_item_status_lists_the_block_of_main(repo: FakeGit) -> None:
    assert BLOCK in later(repo, "status", cwd=worktree(repo)).out


def test_with_no_snapshot_there_is_no_block(repo: FakeGit) -> None:
    (repo.checkout / "local" / "outside.toml").unlink()
    assert "Outside" not in later(repo, "status").out


def test_a_snapshot_that_holds_no_time_is_refused_naming_the_file(repo: FakeGit) -> None:
    (repo.checkout / "local" / "outside.toml").write_text("items = []\n")
    done = later(repo, "status")
    assert (done.status, "outside.toml" in done.err) == (2, True)
