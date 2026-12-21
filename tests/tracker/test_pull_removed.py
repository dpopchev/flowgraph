"""fgraph tracker pull under the resolution tracker removes the item whose counterpart was moved to
the removed state, its reason naming who moved it in the tracker and when."""

from pathlib import Path

import pytest

from tests.functional.fake_git import FakeGit
from tests.tracker.moved import now, pull, pushed, shown
from tests.tracker.pushed import FakeTracker

pytestmark = pytest.mark.command

TRACKER = ("--resolution", "tracker")
LAST_FILE = ".fgraph/tracker-last.toml"
IN_STEP = "the record and the tracker are in step\n"


@pytest.fixture
def repo(tmp_path: Path) -> FakeGit:
    return pushed(tmp_path)


def test_it_says_the_item_in_backlog_is_removed(repo: FakeGit) -> None:
    outcome = pull(repo, FakeTracker(seen=now(later="Removed")), *TRACKER)
    assert (outcome.status, outcome.out) == (0, "S-0002\tAB#3\tremoved\tstate\n")


def test_the_item_in_backlog_is_removed_naming_who_and_when(repo: FakeGit) -> None:
    pull(repo, FakeTracker(seen=now(later="Removed")), *TRACKER)
    reason = "  reason       AB#3 was moved to Removed in the tracker by Ada at 2026-12-11 10:00\n"
    assert reason in shown(repo, "S-0002")


def test_the_started_item_is_removed_on_main_naming_who_and_when(repo: FakeGit) -> None:
    pull(repo, FakeTracker(seen=now(started_state="Removed")), *TRACKER)
    held = shown(repo, "S-0001")
    assert ("bucket       removed" in held, "AB#2 was moved to Removed" in held) == (True, True)


def test_the_started_item_removed_says_its_branch(repo: FakeGit) -> None:
    outcome = pull(repo, FakeTracker(seen=now(started_state="Removed")), *TRACKER)
    assert "branch wi/S-0001-first" in outcome.out


def test_the_removal_and_the_last_written_are_one_commit_of_main(repo: FakeGit) -> None:
    pull(repo, FakeTracker(seen=now(later="Removed")), *TRACKER)
    assert sorted(repo.files_of(repo.heads["main"]) or []) == [
        ".fgraph/items/S-0002.toml",
        LAST_FILE,
    ]


def test_a_second_pull_says_they_are_in_step(repo: FakeGit) -> None:
    pull(repo, FakeTracker(seen=now(later="Removed")), *TRACKER)
    assert pull(repo, FakeTracker(seen=now(later="Removed")), *TRACKER).out == IN_STEP


def test_an_item_not_named_is_asked_and_kept(repo: FakeGit) -> None:
    outcome = pull(
        repo, FakeTracker(seen=now(later="Removed")), "S-0001", "--resolution", "tracker"
    )
    assert (outcome.out, "bucket       backlog" in shown(repo, "S-0002")) == (
        "S-0002  AB#3  state  changed in the tracker by Ada on 2026-12-11 10:00\n"
        "<<<<<<< record\nTo Do\n=======\nRemoved\n>>>>>>> tracker\n"
        "keep the record:   fgraph tracker pull S-0002 --keep\n"
        "take the tracker:  fgraph tracker pull S-0002 --take  (removes S-0002 from the record)\n"
        "\n1 item asked: S-0002\n",
        True,
    )
