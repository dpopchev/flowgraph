"""fgraph tracker pull lists each counterpart tagged tracker.tag-new that no item names, with its
fgraph add line, under every resolution; it writes nothing for it."""

from dataclasses import replace
from pathlib import Path

import pytest

from flowgraph.tracker.port import ExternalName, Seen, TrackerError
from tests.functional.fake_git import FakeGit
from tests.tracker.moved import WHEN, now, pull, pushed
from tests.tracker.pushed import FakeTracker

pytestmark = pytest.mark.command

IN_STEP = "the record and the tracker are in step\n"
LINE = (
    "AB#9\tnew\tMade by hand\tfgraph add story --given TODO --when TODO --then TODO "
    "--description 'what it is' --external-name 'AB#9' -- 'Made by hand'\n"
)


def made(tags: str = "fgraph; story", state: str = "To Do") -> Seen:
    """A counterpart made by hand in the tracker, type Issue, last changed by Ada."""
    return Seen(
        ExternalName("AB#9"),
        "Issue",
        "Made by hand",
        "<div>what it is</div>",
        state,
        tags,
        "Proj",
        "Ada",
        WHEN,
    )


@pytest.fixture
def repo(tmp_path: Path) -> FakeGit:
    return pushed(tmp_path)


def test_a_new_counterpart_is_a_line_with_its_add_line(repo: FakeGit) -> None:
    outcome = pull(repo, FakeTracker(seen=(*now(), made())))
    assert (outcome.status, outcome.out) == (0, LINE)


@pytest.mark.parametrize("resolution", ["tracker", "record"])
def test_it_is_listed_under_every_resolution(repo: FakeGit, resolution: str) -> None:
    outcome = pull(repo, FakeTracker(seen=(*now(), made())), "--resolution", resolution)
    assert outcome.out == LINE


def test_it_is_listed_with_ids_given(repo: FakeGit) -> None:
    outcome = pull(repo, FakeTracker(seen=(*now(), made())), "S-0001", "--resolution", "record")
    assert outcome.out == LINE


def test_it_comes_after_the_drifts_asked(repo: FakeGit) -> None:
    first, second, later = now()
    tracker = FakeTracker(seen=(first, second, replace(later, title="Edited"), made()))
    assert (
        pull(repo, tracker).out
        == f"S-0002\tAB#3\ttitle\tLater\tEdited\tAda\t2026-12-11 10:00\n{LINE}"
    )


def test_an_untagged_counterpart_is_not_listed(repo: FakeGit) -> None:
    assert pull(repo, FakeTracker(seen=(*now(), made("story")))).out == IN_STEP


def test_a_counterpart_in_the_removed_state_is_not_listed(repo: FakeGit) -> None:
    assert pull(repo, FakeTracker(seen=(*now(), made(state="Removed")))).out == IN_STEP


def test_a_counterpart_an_item_names_is_not_listed(repo: FakeGit) -> None:
    assert pull(repo, FakeTracker(seen=now())).out == IN_STEP


def test_nothing_is_committed_when_only_new_items_exist(repo: FakeGit) -> None:
    before = repo.heads["main"]
    pull(repo, FakeTracker(seen=(*now(), made())))
    assert repo.heads["main"] == before


def test_a_tracker_not_reached_exits_2(repo: FakeGit) -> None:
    down = FakeTracker(seen=(*now(), made()), refuses={"read": TrackerError("down")})
    assert pull(repo, down).status == 2


def test_the_item_with_no_mapped_type_is_a_line_with_no_add_line(repo: FakeGit) -> None:
    task = replace(made(), type="Task")
    assert pull(repo, FakeTracker(seen=(*now(), task))).out == "AB#9\tnew\tMade by hand\n"
