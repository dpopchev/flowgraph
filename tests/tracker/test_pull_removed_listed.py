"""A counterpart in any state read as removed, the one tracker.state-removed names or one its list
holds, is a removal made in the tracker and is no new item; the put-back of a pull still writes
the state of the bucket, and a record that names one state twice is read as before."""

from pathlib import Path

import pytest

from flowgraph.tracker.port import Step
from tests.functional.fake_git import FakeGit
from tests.tracker.moved import now, pull, pushed, seen, shown
from tests.tracker.pushed import FakeTracker, Guarding
from tests.tracker.started import run

pytestmark = pytest.mark.command

TRACKER = ("--resolution", "tracker")
RECORD = ("--resolution", "record")
IN_STEP = "the record and the tracker are in step\n"
HEAD = "S-0002  AB#3  state  changed in the tracker by Ada on 2026-12-11 10:00\n"
KEEP = "keep the record:   fgraph tracker pull S-0002 --keep\n"
TAKE = "take the tracker:  fgraph tracker pull S-0002 --take"
CUT = (
    HEAD
    + "<<<<<<< record\nTo Do\n=======\nCut\n>>>>>>> tracker\n"
    + KEEP
    + TAKE
    + "  (removes S-0002 from the record)\n\n1 item asked: S-0002\n"
)


def setting(repo: FakeGit, key: str, value: str) -> None:
    """Run fgraph config set on main; it is accepted."""
    done = run(["config", "set", key, value], repo.checkout, repo, FakeTracker())
    assert done.status == 0, done.err


@pytest.fixture
def repo(tmp_path: Path) -> FakeGit:
    """The pushed record of tests/tracker/moved.py, Cut and Closed listed as removed, In Review
    as in progress."""
    held = pushed(tmp_path)
    setting(held, "tracker.state-removed-also", "Cut, Closed")
    setting(held, "tracker.state-in-progress-also", "In Review")
    return held


def test_a_counterpart_moved_to_a_listed_removed_state_is_removed_under_tracker(
    repo: FakeGit,
) -> None:
    done = pull(repo, FakeTracker(seen=now(later="Cut")), *TRACKER)
    assert (done.status, done.out) == (0, "S-0002\tAB#3\tremoved\tstate\n")


def test_it_names_the_state_it_was_moved_to_in_the_reason(repo: FakeGit) -> None:
    pull(repo, FakeTracker(seen=now(later="Closed")), *TRACKER)
    assert "AB#3 was moved to Closed in the tracker by Ada" in shown(repo, "S-0002")


def test_under_ask_it_is_asked_and_nothing_is_written(repo: FakeGit) -> None:
    before = repo.heads["main"]
    done = pull(repo, FakeTracker(seen=now(later="Cut")))
    assert (done.out, repo.heads["main"]) == (CUT, before)


def test_a_counterpart_in_a_listed_removed_state_that_no_item_names_is_not_listed_as_new(
    repo: FakeGit,
) -> None:
    gone = seen("AB#9", "Made by hand", "Cut", "fgraph")
    assert pull(repo, FakeTracker(seen=(*now(), gone))).out == IN_STEP


def test_a_counterpart_in_a_state_no_key_maps_that_no_item_names_is_still_listed_as_new(
    repo: FakeGit,
) -> None:
    other = seen("AB#9", "Made by hand", "Parked", "fgraph")
    assert "AB#9\tnew\tMade by hand" in pull(repo, FakeTracker(seen=(*now(), other))).out


def test_a_state_drift_to_a_state_no_key_maps_is_not_a_removal_under_tracker(
    repo: FakeGit,
) -> None:
    done = pull(repo, FakeTracker(seen=now(later="Parked")), *TRACKER)
    assert done.out == (
        HEAD
        + "<<<<<<< record\nTo Do\n=======\nParked\n>>>>>>> tracker\n"
        + KEEP
        + "\n1 item asked: S-0002\n"
    )


def test_the_put_back_of_a_state_drift_writes_the_state_of_the_bucket(repo: FakeGit) -> None:
    tracker = FakeTracker(seen=now(started_state="Parked"))
    pull(repo, tracker, *RECORD)
    assert [(each.name, each.state) for each in tracker.stepped] == [("AB#2", "Doing")]


def test_the_put_back_of_a_title_leaves_a_counterpart_in_a_listed_state_where_it_is(
    repo: FakeGit,
) -> None:
    tracker = Guarding(
        seen=(*now(started_state="In Review")[:1], seen("AB#2", "edited", "In Review"))
    )
    tracker.held["AB#2"] = ("In Review", frozenset({"story"}))
    pull(repo, tracker, *RECORD)
    assert tracker.held["AB#2"][0] == "In Review"


def test_the_step_of_a_put_back_names_the_states_its_bucket_lists(repo: FakeGit) -> None:
    tracker = FakeTracker(seen=now(started_state="Parked"))
    pull(repo, tracker, *RECORD)
    step: Step = tracker.stepped[0]
    assert step.read_as == ("In Review",)


# A record that names one state under two keys, as 0.69.0 allowed: completed and removed both Done.
def test_an_open_item_whose_counterpart_is_moved_to_that_state_is_removed_as_before(
    repo: FakeGit,
) -> None:
    setting(repo, "tracker.state-removed", "Done")
    done = pull(repo, FakeTracker(seen=now(later="Done")), *TRACKER)
    assert done.out == "S-0002\tAB#3\tremoved\tstate\n"


def test_it_is_asked_as_a_state_drift_under_ask_as_before(repo: FakeGit) -> None:
    setting(repo, "tracker.state-removed", "Done")
    done = pull(repo, FakeTracker(seen=now(later="Done")))
    assert done.out == CUT.replace("Cut", "Done")
