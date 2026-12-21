"""fgraph tracker pull asks a counterpart moved to the removed state under ask, and under record
steps it back to the state of its item; the item stays as it is and nothing is written to the
record under ask. Under tracker an item with Tasks is removed, and the removed counterpart of a
completed item is asked or put back as any other state is."""

from pathlib import Path

import pytest

from flowgraph.tracker.port import ExternalName, Step
from tests.functional.fake_git import FakeGit
from tests.tracker.moved import now, pull, pushed, seen, shown
from tests.tracker.pushed import FakeTracker
from tests.tracker.started import run
from tests.tracker.test_risk_moves import PUSH, RISK, mapped

pytestmark = pytest.mark.command

ASKED = (
    "S-0002  AB#3  state  changed in the tracker by Ada on 2026-12-11 10:00\n"
    "<<<<<<< record\nTo Do\n=======\nRemoved\n>>>>>>> tracker\n"
    "keep the record:   fgraph tracker pull S-0002 --keep\n"
    "take the tracker:  fgraph tracker pull S-0002 --take  (removes S-0002 from the record)\n"
    "\n1 item asked: S-0002\n"
)
STARTED_ASKED = (
    "S-0001  AB#2  state  changed in the tracker by Ada on 2026-12-11 10:00\n"
    "<<<<<<< record\nDoing\n=======\nRemoved\n>>>>>>> tracker\n"
    "keep the record:   fgraph tracker pull S-0001 --keep\n"
    "take the tracker:  fgraph tracker pull S-0001 --take  (removes S-0001 from the record)\n"
    "\n1 item asked: S-0001\n"
)
COMPLETED_ASKED = (
    "R-0001  AB#1  state  changed in the tracker by Ada on 2026-12-11 10:00\n"
    "<<<<<<< record\nDone\n=======\nRemoved\n>>>>>>> tracker\n"
    "keep the record:   fgraph tracker pull R-0001 --keep\n"
    "\n1 item asked: R-0001\n"
)


@pytest.fixture
def repo(tmp_path: Path) -> FakeGit:
    return pushed(tmp_path)


def test_under_ask_it_is_listed_as_the_other_states_are(repo: FakeGit) -> None:
    outcome = pull(repo, FakeTracker(seen=now(later="Removed")))
    assert (outcome.status, outcome.out) == (0, ASKED)


def test_under_ask_a_started_item_is_listed(repo: FakeGit) -> None:
    assert pull(repo, FakeTracker(seen=now(started_state="Removed"))).out == STARTED_ASKED


def test_under_ask_a_started_item_stays_started(repo: FakeGit) -> None:
    pull(repo, FakeTracker(seen=now(started_state="Removed")))
    assert "bucket       in-progress" in shown(repo, "S-0001")


def test_under_ask_nothing_is_committed(repo: FakeGit) -> None:
    before = repo.heads["main"]
    pull(repo, FakeTracker(seen=now(later="Removed")))
    assert repo.heads["main"] == before


def test_under_ask_nothing_is_written_to_the_tracker(repo: FakeGit) -> None:
    tracker = FakeTracker(seen=now(later="Removed"))
    pull(repo, tracker)
    assert tracker.stepped == []


def test_under_ask_a_second_pull_lists_it_again(repo: FakeGit) -> None:
    pull(repo, FakeTracker(seen=now(later="Removed")))
    assert pull(repo, FakeTracker(seen=now(later="Removed"))).out == ASKED


def test_a_pull_of_an_id_alone_lists_it_under_ask(repo: FakeGit) -> None:
    assert pull(repo, FakeTracker(seen=now(later="Removed")), "S-0002").out == ASKED


def test_under_record_the_counterpart_is_put_back(repo: FakeGit) -> None:
    outcome = pull(repo, FakeTracker(seen=now(later="Removed")), "--resolution", "record")
    assert outcome.out == "S-0002\tAB#3\tput back\tstate\n"


def test_under_record_the_counterpart_is_stepped_back_to_its_state(repo: FakeGit) -> None:
    tracker = FakeTracker(seen=now(later="Removed"))
    pull(repo, tracker, "--resolution", "record")
    assert tracker.stepped == [Step(ExternalName("AB#3"), "To Do", "story", "blocked", False)]


def test_under_record_the_item_stays_in_backlog(repo: FakeGit) -> None:
    pull(repo, FakeTracker(seen=now(later="Removed")), "--resolution", "record")
    assert "bucket       backlog" in shown(repo, "S-0002")


def test_under_record_a_started_item_is_stepped_back_to_doing(repo: FakeGit) -> None:
    tracker = FakeTracker(seen=now(started_state="Removed"))
    pull(repo, tracker, "--resolution", "record")
    assert tracker.stepped == [Step(ExternalName("AB#2"), "Doing", "story", "blocked", False)]


def test_under_tracker_a_started_item_with_tasks_is_removed(repo: FakeGit) -> None:
    pull(repo, FakeTracker(seen=now(started_state="Removed")), "--resolution", "tracker")
    assert "bucket       removed" in shown(repo, "S-0001")


def completed(tmp_path: Path) -> tuple[FakeGit, FakeTracker]:
    """A Risk AB#1 completed with no Task and pushed, its counterpart then moved to Removed."""
    repo, tracker = mapped(tmp_path)
    run(RISK, repo.checkout, repo, tracker)
    run(
        ["complete", "R-0001", "--decision", "d", "--answer", "accepted"],
        repo.checkout,
        repo,
        tracker,
    )
    run(PUSH, repo.checkout, repo, tracker)
    return repo, FakeTracker(seen=(seen("AB#1", "The cache goes stale", "Removed", "risk"),))


def test_the_removed_counterpart_of_a_completed_item_is_asked_under_ask(tmp_path: Path) -> None:
    repo, tracker = completed(tmp_path)
    assert pull(repo, tracker).out == COMPLETED_ASKED


def test_the_removed_counterpart_of_a_completed_item_is_asked_under_tracker(tmp_path: Path) -> None:
    repo, tracker = completed(tmp_path)
    said = pull(repo, tracker, "--resolution", "tracker").out
    assert said == COMPLETED_ASKED


def test_the_removed_counterpart_of_a_completed_item_is_put_back_under_record(
    tmp_path: Path,
) -> None:
    repo, tracker = completed(tmp_path)
    pull(repo, tracker, "--resolution", "record")
    assert tracker.stepped[0].state == "Done"


def test_the_blocked_tag_of_a_removed_counterpart_is_taken_under_ask(repo: FakeGit) -> None:
    tracker = FakeTracker(seen=now(started_state="Removed", started_tags="story; blocked"))
    assert pull(repo, tracker).out == "S-0001\tAB#2\tblocked\tblocked\n" + STARTED_ASKED
