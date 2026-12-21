"""fgraph tracker pull lists a counterpart gone from the area as the drift lists it and writes
nothing for it, under each resolution; the closing line that the two are in step is not printed
beside it. Run on the fake of git and the fake tracker."""

from pathlib import Path

import pytest

from flowgraph.tracker.port import Seen
from tests.functional.fake_git import FakeGit
from tests.tracker.moved import now, pull, pushed, seen, shown
from tests.tracker.pulled import made
from tests.tracker.pushed import FakeTracker
from tests.tracker.test_pull_outside import LINE, NEW_LINE, outside

pytestmark = pytest.mark.command

GONE = "S-0002\tAB#3\tgone\n"
RESOLUTIONS = [(), ("--resolution", "record"), ("--resolution", "tracker")]


@pytest.fixture
def repo(tmp_path: Path) -> FakeGit:
    return pushed(tmp_path)


def without_later(*changed: Seen) -> FakeTracker:
    """The tracker with the counterpart of S-0002 gone, those named in place of the ones held."""
    names = {each.name for each in changed}
    return FakeTracker(
        seen=(*changed, *(each for each in now() if each.name not in names | {"AB#3"}))
    )


@pytest.mark.parametrize("resolution", RESOLUTIONS)
def test_the_gone_counterpart_is_listed_and_the_pull_exits_0(
    repo: FakeGit, resolution: tuple[str, ...]
) -> None:
    outcome = pull(repo, without_later(), *resolution)
    assert (outcome.status, outcome.out) == (0, GONE)


@pytest.mark.parametrize("resolution", RESOLUTIONS)
def test_nothing_is_committed_or_written_to_the_tracker_for_the_gone_counterpart(
    repo: FakeGit, resolution: tuple[str, ...]
) -> None:
    before, tracker = repo.heads["main"], without_later()
    pull(repo, tracker, *resolution)
    assert (repo.heads["main"], tracker.stepped, tracker.texts) == (before, [], [])


def test_the_pull_of_its_id_under_tracker_writes_nothing_either(repo: FakeGit) -> None:
    before, tracker = repo.heads["main"], without_later()
    outcome = pull(repo, tracker, "S-0002", "--resolution", "tracker")
    assert (outcome.out, repo.heads["main"], tracker.stepped) == (GONE, before, [])


def test_the_line_follows_a_title_taken_in_the_same_pull(repo: FakeGit) -> None:
    outcome = pull(repo, without_later(seen("AB#2", "edited", "Doing")), "--resolution", "tracker")
    assert outcome.out == "S-0001\tAB#2\ttaken\ttitle\n" + GONE


def test_the_line_follows_a_drift_asked_in_the_same_pull(repo: FakeGit) -> None:
    outcome = pull(repo, without_later(seen("AB#2", "edited", "Doing")))
    assert outcome.out == (
        "S-0001  AB#2  title  changed in the tracker by Ada on 2026-12-11 10:00\n"
        "<<<<<<< record\nfirst\n=======\nedited\n>>>>>>> tracker\n"
        "keep the record:   fgraph tracker pull S-0001 --keep\n"
        "take the tracker:  fgraph tracker pull S-0001 --take\n"
        "\n1 item asked: S-0001\n" + GONE
    )


def test_the_line_comes_before_a_new_item_and_an_outside_item(repo: FakeGit) -> None:
    held = tuple(each for each in now() if each.name != "AB#3")
    outcome = pull(repo, FakeTracker(seen=(*held, made(), outside())))
    assert outcome.out == GONE + NEW_LINE + LINE


def test_the_item_stays_in_backlog(repo: FakeGit) -> None:
    pull(repo, without_later(), "--resolution", "tracker")
    assert "bucket       backlog" in shown(repo, "S-0002")
