"""A move of a work item whose counterpart a person moved to a state its bucket lists: the
completion steps it on to the state of completed, a block leaves its state."""

from pathlib import Path

import pytest

from tests.functional.fake_git import FakeGit
from tests.tracker.landing import UNCHECKED_WARNING
from tests.tracker.pushed import MAPPING, Guarding, token_line
from tests.tracker.test_move_steps import BLOCK, PUSH, record, run, started

pytestmark = pytest.mark.command

ALSO = '"state-in-progress-also" = "In Review"\n'


@pytest.fixture
def repo(tmp_path: Path) -> FakeGit:
    """A repository of a Feature and two Stories, In Review listed as in progress."""
    (tmp_path / "project").mkdir()
    return record(tmp_path, MAPPING + ALSO + token_line(tmp_path / "project"))


@pytest.fixture
def pushed(repo: FakeGit) -> Guarding:
    """The tracker the record is pushed to: F-0001 is AB#1, S-0001 AB#2 and S-0002 AB#3."""
    tracker = Guarding()
    run(PUSH, repo.checkout, repo, tracker)
    return tracker


def test_a_block_leaves_the_counterpart_in_review_with_no_warning(
    repo: FakeGit, pushed: Guarding
) -> None:
    worktree = started(repo, pushed)
    pushed.held["AB#2"] = ("In Review", frozenset({"story"}))
    done = run(BLOCK, worktree, repo, pushed)
    assert (done.err, pushed.held["AB#2"]) == ("", ("In Review", frozenset({"story", "blocked"})))


def test_a_completion_steps_the_counterpart_from_in_review_to_the_state_of_completed(
    repo: FakeGit, pushed: Guarding
) -> None:
    worktree = started(repo, pushed)
    pushed.held["AB#2"] = ("In Review", frozenset({"story"}))
    run(["start", "T-0001"], worktree, repo, pushed)
    (worktree / "one.txt").write_text("the work\n", encoding="utf-8")
    done = repo.commit_all(worktree, "feat: do the work")
    run(["complete", "T-0001", "--commit", done], worktree, repo, pushed)
    landed = run(["land", "S-0001", "--message", "feat: land S-0001"], repo.checkout, repo, pushed)
    assert (landed.err, pushed.held["AB#2"][0]) == (UNCHECKED_WARNING, "Done")
