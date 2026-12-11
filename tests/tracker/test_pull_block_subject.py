"""The commit of the branch of a started work item that fgraph tracker pull blocks or unblocks
names the block or the unblock (U-0112#1)."""

from pathlib import Path

import pytest

from tests.functional.fake_git import FakeGit
from tests.tracker.moved import now, pull, pushed
from tests.tracker.pushed import FakeTracker
from tests.tracker.started import BRANCH

pytestmark = pytest.mark.command

TAGGED = now(started_tags="story; blocked")


@pytest.fixture
def repo(tmp_path: Path) -> FakeGit:
    return pushed(tmp_path)


def last_subject(repo: FakeGit) -> str:
    """The subject of the last commit of the branch of S-0001."""
    return repo.subjects(BRANCH)[-1][1]


def test_a_pull_that_blocks_names_the_block(repo: FakeGit) -> None:
    pull(repo, FakeTracker(seen=TAGGED))
    assert last_subject(repo) == "fgraph: block S-0001 tagged blocked in the tracker"


def test_a_pull_that_unblocks_names_the_unblock(repo: FakeGit) -> None:
    pull(repo, FakeTracker(seen=TAGGED))
    pull(repo, FakeTracker(seen=now()))
    assert last_subject(repo) == "fgraph: unblock S-0001, its tag taken off in the tracker"
