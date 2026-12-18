"""S-0365: fgraph tracker pull keeps the outside items in progress it read in the snapshot.

Given a pushed record on main, with local/ ignored by git, and under the area of the tracker 2
outside items in progress, when fgraph tracker pull is run, the file local/outside.toml holds the
time of the read and both items, the head of main does not move under every resolution, a pull
that reads none writes the time and no item, and a pull whose read is refused leaves the file.
"""

import tomllib
from pathlib import Path

import pytest

from flowgraph.tracker.port import TrackerError
from tests.functional.fake_git import FakeGit
from tests.tracker.moved import now, pull, pushed
from tests.tracker.outside_items import outside
from tests.tracker.pushed import FakeTracker
from tests.tracker.started import run

pytestmark = pytest.mark.functional

SNAPSHOT = """\
seen = 2026-01-01T12:00:00Z

[[items]]
name = "AB#10"
type = "Impediment"
state = "Doing"
title = "Outside work 10"
changed_by = "Ada"

[[items]]
name = "AB#11"
type = "Impediment"
state = "Doing"
title = "Outside work 11"
changed_by = "Ada"
"""


@pytest.fixture
def repo(tmp_path: Path) -> FakeGit:
    return pushed(tmp_path)


def file_of(repo: FakeGit) -> Path:
    """The file of the snapshot, beside the record of main."""
    return repo.checkout / "local" / "outside.toml"


def two() -> FakeTracker:
    """A tracker whose area holds the three counterparts and 2 outside items in progress."""
    return FakeTracker(seen=(*now(), outside(10), outside(11)))


def test_the_file_holds_the_time_of_the_read_and_both_items_with_their_five_fields(
    repo: FakeGit,
) -> None:
    pull(repo, two())
    assert tomllib.loads(file_of(repo).read_text(encoding="utf-8")) == tomllib.loads(SNAPSHOT)


@pytest.mark.parametrize("resolution", ["record", "tracker"])
def test_the_head_of_main_does_not_move_under_a_resolution_given(
    repo: FakeGit, resolution: str
) -> None:
    before = repo.heads["main"]
    pull(repo, two(), "--resolution", resolution)
    assert repo.heads["main"] == before


def test_the_head_of_main_does_not_move_under_ask_and_the_snapshot_is_written(
    repo: FakeGit,
) -> None:
    asked = run(
        ["config", "set", "tracker.resolution-text", "ask"], repo.checkout, repo, FakeTracker()
    )
    before = repo.heads["main"]
    pull(repo, two())
    assert (asked.status, repo.heads["main"] == before, file_of(repo).is_file()) == (0, True, True)


def test_a_pull_that_reads_no_outside_item_writes_its_time_and_no_item(repo: FakeGit) -> None:
    pull(repo, FakeTracker(seen=now()))
    assert tomllib.loads(file_of(repo).read_text(encoding="utf-8")) == {
        "seen": tomllib.loads(SNAPSHOT)["seen"],
        "items": [],
    }


def test_a_pull_whose_read_is_refused_leaves_the_snapshot_as_it_was(repo: FakeGit) -> None:
    pull(repo, two())
    before = file_of(repo).read_text(encoding="utf-8")
    pull(repo, FakeTracker(refuses={"read": TrackerError("down")}))
    assert file_of(repo).read_text(encoding="utf-8") == before
