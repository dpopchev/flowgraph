"""fgraph tracker pull keeps the outside items it read in progress in local/outside.toml, with the
time of the read, under every resolution, and prints no more than it did (S-0365)."""

from pathlib import Path

import pytest

from flowgraph.snapshot import OutsideItem, Snapshot
from flowgraph.tracker.port import TrackerError
from flowgraph.tracker.snapshot_file import read_snapshot
from tests.functional.fake_git import FakeGit
from tests.tracker.moved import now, pull, pushed
from tests.tracker.outside_items import outside, outside_seven
from tests.tracker.pushed import AT, FakeTracker
from tests.tracker.started import run

pytestmark = pytest.mark.functional


@pytest.fixture
def repo(tmp_path: Path) -> FakeGit:
    return pushed(tmp_path)


def kept(repo: FakeGit) -> Snapshot | None:
    """The snapshot beside the record of main."""
    return read_snapshot(repo.checkout / ".fgraph")


def test_the_pull_keeps_the_items_in_progress_it_read_with_the_time(repo: FakeGit) -> None:
    pull(repo, FakeTracker(seen=(*now(), *outside_seven())))
    held = kept(repo)
    assert held is not None
    assert (held.seen_at, len(held.items), held.items[0]) == (
        AT,
        7,
        OutsideItem("AB#10", "Impediment", "Doing", "Outside work 10", "Ada"),
    )


def test_a_pull_that_reads_none_keeps_an_empty_snapshot_with_its_time(repo: FakeGit) -> None:
    pull(repo, FakeTracker(seen=now()))
    assert kept(repo) == Snapshot(AT, ())


def test_a_pull_under_a_resolution_set_to_ask_keeps_the_snapshot(repo: FakeGit) -> None:
    asked = run(
        ["config", "set", "tracker.resolution-text", "ask"], repo.checkout, repo, FakeTracker()
    )
    assert asked.status == 0
    pull(repo, FakeTracker(seen=(*now(), outside(7))))
    held = kept(repo)
    assert held is not None
    assert [each.name for each in held.items] == ["AB#7"]


def test_the_next_pull_replaces_the_snapshot_whole(repo: FakeGit) -> None:
    pull(repo, FakeTracker(seen=(*now(), *outside_seven())))
    pull(repo, FakeTracker(seen=(*now(), outside(7))))
    held = kept(repo)
    assert held is not None
    assert [each.name for each in held.items] == ["AB#7"]


def test_a_pull_that_cannot_read_the_tracker_keeps_the_snapshot_it_had(repo: FakeGit) -> None:
    pull(repo, FakeTracker(seen=(*now(), outside(7))))
    before = kept(repo)
    pull(repo, FakeTracker(refuses={"read": TrackerError("down")}))
    assert kept(repo) == before


def test_the_snapshot_is_no_commit_of_main(repo: FakeGit) -> None:
    before = repo.heads["main"]
    pull(repo, FakeTracker(seen=(*now(), outside(7))))
    assert repo.heads["main"] == before
