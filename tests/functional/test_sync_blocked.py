"""The steps of B-0185: fgraph sync at an uncommitted edit, once its Task is blocked.

Run in process on the fake of the port of git, as tests/functional/test_sync.py runs; the block
of the Task does not let the sync run, so the refusal names the commit alone, never the block.
"""

from pathlib import Path

import pytest

from tests.functional.command import Outcome, fgraph_on_fake
from tests.functional.fake_git import FakeGit

pytestmark = pytest.mark.functional

ADD_STORY = [
    "add",
    "story",
    "Raise the Stories fgraph lists from 0 to 1",
    "--given",
    "a state",
    "--when",
    "an action",
    "--then",
    "another",
]
ADD_TASK = [
    "add",
    "task",
    "a task title",
    "--parent",
    "S-0001",
    "--output",
    "an output",
    "--check",
    "make test",
]
BLOCK = ["block", "T-0001", "--reason", "x", "--waiting-on", "coordinator"]
WORKTREE = Path("project.worktrees") / "S-0001-raise-the-stories-fgraph"
COMMIT_THEN_SYNC = "-- commit the Task's work, then sync"


@pytest.fixture
def repo(tmp_path: Path) -> FakeGit:
    """The repository whose S-0001 is started, its Task T-0001 started in the worktree."""
    repo = FakeGit(tmp_path / "project")
    (repo.checkout / "README.md").write_text("a project\n", encoding="utf-8")
    repo.commit_all(repo.checkout, "write README.md", "README.md")
    record = repo.checkout / ".fgraph"
    record.mkdir()
    (record / "config.toml").write_text("[development]\nenabled = true\n", encoding="utf-8")
    repo.commit_all(repo.checkout, "chore: turn the development on")
    for argv in (ADD_STORY, ADD_TASK, ["start", "S-0001"]):
        fgraph_on_fake(argv, repo.checkout, repo)
    fgraph_on_fake(["start", "T-0001"], tmp_path_of(repo) / WORKTREE, repo)
    return repo


def tmp_path_of(repo: FakeGit) -> Path:
    """The folder that holds the checkout of the repository of the test."""
    return repo.checkout.parent


@pytest.fixture
def refused(repo: FakeGit) -> Outcome:
    """The sync in the worktree after its Task is blocked, with README.md edited and uncommitted."""
    worktree = tmp_path_of(repo) / WORKTREE
    (worktree / "README.md").write_text("changed\n", encoding="utf-8")
    fgraph_on_fake(BLOCK, worktree, repo)
    return fgraph_on_fake(["sync"], worktree, repo)


def last_line(outcome: Outcome) -> str:
    """The last line of the error output of a run."""
    return outcome.err.splitlines()[-1]


def test_sync_after_the_block_exits_two(refused: Outcome) -> None:
    assert refused.status == 2


def test_the_edit_is_unchanged_after_the_refused_sync(refused: Outcome, repo: FakeGit) -> None:
    text = (tmp_path_of(repo) / WORKTREE / "README.md").read_text(encoding="utf-8")
    assert (refused.status, text) == (2, "changed\n")


@pytest.mark.xfail(strict=True, reason="B-0185: the refusal still tells to block the Task")
def test_the_refusal_ends_with_commit_then_sync(refused: Outcome) -> None:
    assert last_line(refused).endswith(COMMIT_THEN_SYNC)


@pytest.mark.xfail(strict=True, reason="B-0185: the refusal still tells to block the Task")
def test_the_refusal_holds_no_block_the_task(refused: Outcome) -> None:
    assert "block the Task" not in last_line(refused)
