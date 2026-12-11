"""Once the add line a pull printed is run, the next pull lists nothing for that item and the next
push creates no second counterpart: a guard, since the work that makes it hold is in other Tasks."""

import shlex
from pathlib import Path

import pytest

from tests.functional.fake_git import FakeGit
from tests.tracker.moved import now, pull, pushed
from tests.tracker.pushed import FakeTracker
from tests.tracker.started import PUSH, run
from tests.tracker.test_pull_new import IN_STEP, made

pytestmark = pytest.mark.command


@pytest.fixture
def tracker() -> FakeTracker:
    """The tracker after the push, and a story made by hand in To Do, tagged for fgraph."""
    return FakeTracker(seen=(*now(), made()))


@pytest.fixture
def repo(tmp_path: Path, tracker: FakeTracker) -> FakeGit:
    """The pushed record, the line the pull printed run with its TODO parts filled."""
    kept = pushed(tmp_path)
    line = pull(kept, tracker).out.split("\t")[3]
    argv = [("a state" if each == "TODO" else each) for each in shlex.split(line)[1:]]
    run(argv, kept.checkout, kept, FakeTracker())
    return kept


def test_a_second_pull_says_they_are_in_step(repo: FakeGit, tracker: FakeTracker) -> None:
    assert pull(repo, tracker).out == IN_STEP


def test_the_second_pull_leaves_the_record_unchanged(repo: FakeGit, tracker: FakeTracker) -> None:
    before = repo.heads["main"]
    pull(repo, tracker)
    assert repo.heads["main"] == before


def test_the_next_push_creates_no_second_counterpart(repo: FakeGit, tracker: FakeTracker) -> None:
    run(PUSH, repo.checkout, repo, tracker)
    assert tracker.created == []
