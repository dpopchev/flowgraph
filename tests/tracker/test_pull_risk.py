"""The criterion of S-0324, drift and pull: the counterpart of a Risk is read as that of any item.

A title or a description edited in the tracker is a drift, a Risk moved to Removed is removed, the
tag blocked blocks a Risk started, and a new counterpart of the type of the Risk is listed with no
add line, since fgraph add risk takes no external name. Run on the fake of git and the fake tracker.
"""

from pathlib import Path

import pytest

from flowgraph.tracker.port import ExternalName, Seen
from tests.functional.fake_git import FakeGit
from tests.tracker.pushed import FakeTracker
from tests.tracker.started import run
from tests.tracker.test_risk_moves import PUSH, RISK, TASK, WORKTREE, mapped

pytestmark = pytest.mark.command

WHEN = "2026-12-11T10:00:00Z"


def seen(name: str, title: str, state: str = "To Do", tags: str = "risk") -> Seen:
    """What the tracker holds of the counterpart of a Risk, last changed by Ada."""
    return Seen(ExternalName(name), "Issue", title, "", state, tags, "Proj", "Ada", WHEN)


@pytest.fixture
def pushed(tmp_path: Path) -> FakeGit:
    """Two Risks, R-0001 started and R-0002 in Backlog, pushed as AB#1 and AB#2."""
    repo, tracker = mapped(tmp_path)
    main = repo.checkout
    for argv in ([*RISK, "--complexity", "low"], TASK, [*RISK[:2], "A second event", *RISK[3:]]):
        run(argv, main, repo, tracker)
    for argv in (PUSH, ["start", "R-0001"]):
        run(argv, main, repo, tracker)
    return repo


def held(*changed: Seen) -> tuple[Seen, ...]:
    """The counterparts of both Risks in step, each in place of the one the changed ones name."""
    names = {each.name for each in changed}
    in_step = (seen("AB#1", "The cache goes stale", "Doing"), seen("AB#2", "A second event"))
    return (*changed, *(each for each in in_step if each.name not in names))


def pull(repo: FakeGit, tracker: FakeTracker, *more: str) -> str:
    """The output of fgraph tracker pull on main, the words given after it."""
    return run(["tracker", "pull", *more], repo.checkout, repo, tracker).out


def test_a_title_edited_in_the_tracker_is_a_drift_of_the_risk(pushed: FakeGit) -> None:
    tracker = FakeTracker(seen=held(seen("AB#2", "A second event, edited")))
    drift = run(["tracker", "drift"], pushed.checkout, pushed, tracker)
    assert (drift.status, drift.out) == (
        0,
        "R-0002\tAB#2\ttitle\tA second event\tA second event, edited\tAda\t2026-12-11 10:00\n",
    )


def test_the_title_is_taken_under_tracker_and_the_risk_holds_it(pushed: FakeGit) -> None:
    tracker = FakeTracker(seen=held(seen("AB#2", "Edited")))
    taken = pull(pushed, tracker, "--resolution", "tracker")
    shown = run(["show", "R-0002"], pushed.checkout, pushed, tracker).out
    assert (taken, shown.startswith("R-0002  Edited")) == ("R-0002\tAB#2\ttaken\ttitle\n", True)


def test_a_risk_in_backlog_moved_to_removed_in_the_tracker_is_removed_under_tracker(
    pushed: FakeGit,
) -> None:
    tracker = FakeTracker(seen=held(seen("AB#2", "A second event", "Removed")))
    said = pull(pushed, tracker, "--resolution", "tracker")
    shown = run(["show", "R-0002"], pushed.checkout, pushed, tracker).out
    assert (said, "bucket       removed" in shown) == ("R-0002\tAB#2\tremoved\tstate\n", True)


def test_the_tag_blocked_on_a_started_risk_blocks_it_in_its_worktree(pushed: FakeGit) -> None:
    tracker = FakeTracker(seen=held(seen("AB#1", "The cache goes stale", "Doing", "risk; blocked")))
    said = pull(pushed, tracker)
    tree = pushed.checkout.parent / "project.worktrees" / WORKTREE
    shown = run(["show", "R-0001"], tree, pushed, tracker).out
    assert (said, "in-progress, blocked" in shown) == ("R-0001\tAB#1\tblocked\tblocked\n", True)


def test_a_risk_moved_to_done_in_the_tracker_is_asked_and_never_completed(pushed: FakeGit) -> None:
    tracker = FakeTracker(seen=held(seen("AB#2", "A second event", "Done")))
    said = pull(pushed, tracker)
    shown = run(["show", "R-0002"], pushed.checkout, pushed, tracker).out
    assert (said, "bucket       backlog" in shown) == (
        "R-0002  AB#2  state  changed in the tracker by Ada on 2026-12-11 10:00\n"
        "<<<<<<< record\nTo Do\n=======\nDone\n>>>>>>> tracker\n"
        "keep the record:   fgraph tracker pull R-0002 --keep\n"
        "\n1 item asked: R-0002\n",
        True,
    )


def test_a_new_counterpart_of_the_type_of_the_risk_is_listed_with_no_add_line(
    pushed: FakeGit,
) -> None:
    tracker = FakeTracker(seen=held(seen("AB#9", "Found in the tracker", tags="fgraph; risk")))
    assert pull(pushed, tracker) == "AB#9\tnew\tFound in the tracker\n"
