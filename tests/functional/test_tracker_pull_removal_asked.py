"""A removal made in the tracker is asked before fgraph takes it.

Given a started work item whose counterpart a person moved to the removed state, under the
resolution ask, when fgraph tracker pull is run, the removal is listed as asked and the item stays
started with nothing written to the record or the tracker; the pull of that id with --resolution
tracker removes it, who and when named; with --resolution record the counterpart is stepped back
to the state of the item; and a block made with the blocked tag is still taken with no question.
"""

from pathlib import Path

import pytest

from flowgraph.tracker.port import ExternalName, Step
from tests.functional.fake_git import FakeGit
from tests.tracker.moved import now, pull, pushed, shown
from tests.tracker.pushed import FakeTracker

pytestmark = pytest.mark.functional

ASKED = (
    "S-0001  AB#2  state  changed in the tracker by Ada on 2026-12-11 10:00\n"
    "<<<<<<< record\nDoing\n=======\nRemoved\n>>>>>>> tracker\n"
    "keep the record:   fgraph tracker pull S-0001 --keep\n"
    "take the tracker:  fgraph tracker pull S-0001 --take  (removes S-0001 from the record)\n"
    "\n1 item asked: S-0001\n"
)


@pytest.fixture
def repo(tmp_path: Path) -> FakeGit:
    return pushed(tmp_path)


def removed() -> FakeTracker:
    """The tracker after a person moved the counterpart of the started item to Removed."""
    return FakeTracker(seen=now(started_state="Removed"))


def test_the_removal_is_listed_as_asked(repo: FakeGit) -> None:
    assert pull(repo, removed()).out == ASKED


def test_nothing_is_committed_for_the_asked_removal(repo: FakeGit) -> None:
    before = repo.heads["main"]
    pull(repo, removed())
    assert repo.heads["main"] == before


def test_nothing_is_written_to_the_tracker_for_the_asked_removal(repo: FakeGit) -> None:
    tracker = removed()
    pull(repo, tracker)
    assert tracker.stepped == []


def test_the_item_stays_started_under_ask(repo: FakeGit) -> None:
    pull(repo, removed())
    assert "bucket       in-progress" in shown(repo, "S-0001")


def test_the_pull_of_its_id_under_tracker_removes_it_naming_who_and_when(repo: FakeGit) -> None:
    pull(repo, removed(), "S-0001", "--resolution", "tracker")
    reason = "AB#2 was moved to Removed in the tracker by Ada at 2026-12-11 10:00"
    assert reason in shown(repo, "S-0001")


def test_the_pull_of_its_id_under_record_steps_the_counterpart_back(repo: FakeGit) -> None:
    tracker = removed()
    pull(repo, tracker, "S-0001", "--resolution", "record")
    assert tracker.stepped == [Step(ExternalName("AB#2"), "Doing", "story", "blocked", False)]


def test_a_block_made_with_the_blocked_tag_is_taken_with_no_question(repo: FakeGit) -> None:
    tracker = FakeTracker(seen=now(started_tags="story; blocked"))
    assert pull(repo, tracker).out == "S-0001\tAB#2\tblocked\tblocked\n"
