"""fgraph tracker pull lists each counterpart tagged tracker.tag-new that no item names, with its
fgraph add line, under every resolution; it writes nothing for it."""

from dataclasses import replace
from pathlib import Path

import pytest

from flowgraph.tracker.port import TrackerError
from tests.functional.fake_git import FakeGit
from tests.tracker.moved import now, pull, pushed
from tests.tracker.pulled import IN_STEP, made
from tests.tracker.pushed import FakeTracker

pytestmark = pytest.mark.command

LINE = (
    "AB#9\tnew\tMade by hand\tfgraph add story --given TODO --when TODO --then TODO "
    "--description 'what it is' --external-name 'AB#9' -- 'Made by hand'\n"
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
        == "S-0002  AB#3  title  changed in the tracker by Ada on 2026-12-11 10:00\n"
        "<<<<<<< record\nLater\n=======\nEdited\n>>>>>>> tracker\n"
        "keep the record:   fgraph tracker pull S-0002 --keep\n"
        "take the tracker:  fgraph tracker pull S-0002 --take\n"
        f"\n1 item asked: S-0002\n{LINE}"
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
