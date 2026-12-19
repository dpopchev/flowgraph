"""A counterpart that is gone from the area of the tracker is reported by fgraph tracker drift.

Given a pushed work item whose counterpart was deleted in the tracker or moved out of the area
fgraph reads, when fgraph tracker drift is run, it prints one line with the id of the work item,
its external name and the word gone, and writes nothing to the record or to the tracker.
"""

from pathlib import Path

import pytest

from tests.functional.fake_git import FakeGit
from tests.tracker.moved import now, pushed, run
from tests.tracker.pushed import FakeTracker

pytestmark = pytest.mark.functional

DRIFT = ["tracker", "drift"]


@pytest.fixture
def repo(tmp_path: Path) -> FakeGit:
    return pushed(tmp_path)


def drift(repo: FakeGit, tracker: FakeTracker) -> tuple[int, str]:
    """The exit status and the output of fgraph tracker drift on main."""
    outcome = run(DRIFT, repo.checkout, repo, tracker)
    return outcome.status, outcome.out


def test_a_counterpart_the_read_did_not_return_is_one_line_with_the_word_gone(
    repo: FakeGit,
) -> None:
    held = tuple(each for each in now() if each.name != "AB#3")
    assert drift(repo, FakeTracker(seen=held)) == (0, "S-0002\tAB#3\tgone\n")


def test_a_started_item_whose_counterpart_is_gone_is_told_the_same_way(repo: FakeGit) -> None:
    held = tuple(each for each in now() if each.name != "AB#2")
    assert drift(repo, FakeTracker(seen=held)) == (0, "S-0001\tAB#2\tgone\n")


def test_the_line_comes_after_the_drifts_and_the_closing_line_is_not_printed(repo: FakeGit) -> None:
    held = tuple(each for each in now(started_state="To Do") if each.name != "AB#3")
    assert drift(repo, FakeTracker(seen=held)) == (
        0,
        "S-0001\tAB#2\tstate\tDoing\tTo Do\tAda\t2026-12-11 10:00\nS-0002\tAB#3\tgone\n",
    )


def test_nothing_is_written_to_the_record_or_to_the_tracker(repo: FakeGit) -> None:
    before, tracker = repo.subjects("main"), FakeTracker(seen=now()[:2])
    drift(repo, tracker)
    written = (repo.subjects("main"), repo.uncommitted(repo.checkout))
    assert (written, tracker.stepped, tracker.texts, tracker.created) == ((before, []), [], [], [])


def test_the_counterpart_of_an_item_removed_is_not_judged(repo: FakeGit) -> None:
    run(["remove", "S-0002", "--reason", "not wanted"], repo.checkout, repo, FakeTracker())
    held = tuple(each for each in now() if each.name != "AB#3")
    assert drift(repo, FakeTracker(seen=held)) == (0, "the record and the tracker are in step\n")
