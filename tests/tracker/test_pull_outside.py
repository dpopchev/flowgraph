"""fgraph tracker pull lists each outside item in progress as one line, none for a counterpart an
item names, an outside item in another state, or one in the removed state, and writes nothing
for an outside item."""

from dataclasses import replace
from pathlib import Path

import pytest

from flowgraph.tracker.port import ExternalName, Seen
from tests.functional.fake_git import FakeGit
from tests.tracker.moved import WHEN, now, pull, pushed
from tests.tracker.pulled import IN_STEP, made
from tests.tracker.pushed import FakeTracker

pytestmark = pytest.mark.command

LINE = "AB#7\toutside\tImpediment\tDoing\tOutside work\n"
NEW_LINE = (
    "AB#9\tnew\tMade by hand\tfgraph add story --given TODO --when TODO --then TODO "
    "--description 'what it is' --external-name 'AB#9' -- 'Made by hand'\n"
)


@pytest.fixture
def repo(tmp_path: Path) -> FakeGit:
    return pushed(tmp_path)


def outside(state: str = "Doing", tags: str = "") -> Seen:
    """A counterpart no item names, of a type the mapping does not hold, last changed by Ada."""
    name = ExternalName("AB#7")
    return Seen(name, "Impediment", "Outside work", "", state, tags, "Proj", "Ada", WHEN)


def test_an_outside_item_in_progress_is_a_line(repo: FakeGit) -> None:
    assert pull(repo, FakeTracker(seen=(*now(), outside()))).out == LINE


def test_an_outside_item_not_in_progress_is_not_listed(repo: FakeGit) -> None:
    assert pull(repo, FakeTracker(seen=(*now(), outside(state="To Do")))).out == IN_STEP


def test_an_outside_item_in_the_removed_state_is_not_listed(repo: FakeGit) -> None:
    assert pull(repo, FakeTracker(seen=(*now(), outside(state="Removed")))).out == IN_STEP


def test_a_tagged_item_in_progress_is_listed_once_by_its_add_line(repo: FakeGit) -> None:
    tagged = made("fgraph; story", state="Doing")
    assert pull(repo, FakeTracker(seen=(*now(), tagged))).out == NEW_LINE


def test_the_pull_calls_no_write_for_an_outside_item(repo: FakeGit) -> None:
    tracker = FakeTracker(seen=(*now(), outside()))
    pull(repo, tracker)
    assert (tracker.calls.count("write_text"), tracker.created, tracker.stepped) == (0, [], [])


def test_the_pull_writes_no_text_for_an_outside_item(repo: FakeGit) -> None:
    tracker = FakeTracker(seen=(*now(), outside()))
    pull(repo, tracker)
    assert tracker.texts == []


def test_the_pull_leaves_main_as_it_was_for_an_outside_item(repo: FakeGit) -> None:
    before = repo.heads["main"]
    pull(repo, FakeTracker(seen=(*now(), outside())))
    assert repo.heads["main"] == before


def test_an_outside_item_comes_after_the_drifts_asked(repo: FakeGit) -> None:
    first, second, later = now()
    tracker = FakeTracker(seen=(first, second, replace(later, title="Edited"), outside()))
    assert pull(repo, tracker).out == (
        "S-0002  AB#3  title  changed in the tracker by Ada on 2026-12-11 10:00\n"
        "<<<<<<< record\nLater\n=======\nEdited\n>>>>>>> tracker\n"
        "keep the record:   fgraph tracker pull S-0002 --keep\n"
        "take the tracker:  fgraph tracker pull S-0002 --take\n"
        f"\n1 item asked: S-0002\n{LINE}"
    )
