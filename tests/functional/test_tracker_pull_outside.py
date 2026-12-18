"""The criterion of S-0362: with a counterpart in progress that an item names and an outside item
in progress of a type the mapping does not hold, fgraph tracker pull prints one line for the
outside item, none for the counterpart, and leaves the record and the tracker unchanged."""

from pathlib import Path

import pytest

from flowgraph.tracker.port import ExternalName, Seen
from tests.functional.fake_git import FakeGit
from tests.tracker.moved import WHEN, now, pull, pushed
from tests.tracker.pushed import FakeTracker

pytestmark = pytest.mark.functional

LINE = "AB#7\toutside\tImpediment\tDoing\tOutside work\n"


def outside() -> Seen:
    """An outside item in progress, of a type the mapping does not hold, last changed by Ada."""
    return Seen(
        ExternalName("AB#7"), "Impediment", "Outside work", "", "Doing", "", "Proj", "Ada", WHEN
    )


@pytest.fixture
def repo(tmp_path: Path) -> FakeGit:
    return pushed(tmp_path)


def test_the_outside_item_in_progress_is_one_line(repo: FakeGit) -> None:
    assert pull(repo, FakeTracker(seen=(*now(), outside()))).out == LINE


def test_the_pull_exits_zero(repo: FakeGit) -> None:
    assert pull(repo, FakeTracker(seen=(*now(), outside()))).status == 0


def test_the_counterpart_an_item_names_is_no_line(repo: FakeGit) -> None:
    assert "AB#2" not in pull(repo, FakeTracker(seen=(*now(), outside()))).out


def test_the_pull_calls_no_write_to_the_tracker(repo: FakeGit) -> None:
    tracker = FakeTracker(seen=(*now(), outside()))
    pull(repo, tracker)
    assert (tracker.calls.count("write_text"), tracker.created, tracker.stepped) == (0, [], [])


def test_the_pull_leaves_main_as_it_was(repo: FakeGit) -> None:
    before = repo.heads["main"]
    pull(repo, FakeTracker(seen=(*now(), outside())))
    assert repo.heads["main"] == before
