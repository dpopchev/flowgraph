"""The criterion of the check at the complete: a Task whose check fails is not completed.

Run end to end through `run` on the fake of the port of git, tests/functional/fake_git.py; no git
process is started (F-0047#1). The Task is started and completed in the worktree of its Story,
where its work is.
"""

from collections.abc import Sequence
from datetime import UTC, datetime
from pathlib import Path
from typing import Unpack

import pytest

from flowgraph.cli import run_gate
from tests.functional.command import Effects, Outcome, fgraph_on_fake
from tests.functional.fake_git import FakeGit

pytestmark = pytest.mark.functional

GATED: Effects = {"run_gate": run_gate, "run_check": run_gate}

NOW = datetime(2026, 1, 1, tzinfo=UTC)
CRITERION = ("--given", "a state", "--when", "an action", "--then", "another")
TITLE = "Raise the Stories fgraph lists from 0 to 1"
ADD_STORY = ["add", "story", TITLE, *CRITERION]
WORKTREE = Path("project.worktrees") / "S-0001-raise-the-stories-fgraph"
ON = "[development]\nenabled = true\n"


def fgraph(argv: Sequence[str], cwd: Path, repo: FakeGit, **effects: Unpack[Effects]) -> Outcome:
    """Run the command in cwd on the repository of the test, given those effects."""
    return fgraph_on_fake(argv, cwd, repo, **effects)


@pytest.fixture
def repo(tmp_path: Path) -> FakeGit:
    """The repository of the test, its checkout of main at tmp_path / "project"."""
    return FakeGit(tmp_path / "project")


def started_task(repo: FakeGit, check: str) -> Path:
    """The worktree of a started Story that holds T-0001, started, whose check is the command."""
    checkout = repo.checkout
    record = checkout / ".fgraph"
    record.mkdir(parents=True)
    (record / "config.toml").write_text(ON, encoding="utf-8")
    repo.commit_all(checkout, "chore: turn the development on")
    add_task = ["add", "task", "a title", "--parent", "S-0001", "--output", "an output"]
    for argv in (ADD_STORY, [*add_task, "--check", check], ["start", "S-0001"]):
        fgraph(argv, checkout, repo, **GATED)
    worktree = repo.checkout.parent / WORKTREE
    fgraph(["start", "T-0001"], worktree, repo, **GATED)
    return worktree


def complete(worktree: Path, repo: FakeGit) -> Outcome:
    """Complete T-0001 in the worktree, at the commit its branch is on."""
    sha = repo.head(worktree).sha
    return fgraph(["complete", "T-0001", "--commit", sha], worktree, repo, **GATED)


class TestACompleteOfATaskWhoseCheckFails:
    @pytest.fixture
    def worktree(self, repo: FakeGit) -> Path:
        return started_task(repo, "exit 2")

    def test_complete_exits_with_two_and_names_the_task_the_command_and_the_status(
        self, worktree: Path, repo: FakeGit
    ) -> None:
        refused = complete(worktree, repo)
        said = 'fgraph: error: T-0001 cannot complete: its check "exit 2" exited with status 2'
        assert (refused.status, refused.err.splitlines()[-1:]) == (2, [said])

    def test_the_task_stays_started(self, worktree: Path, repo: FakeGit) -> None:
        complete(worktree, repo)
        assert f"  S-0001  0/1 T  {TITLE}\n" in fgraph(["status"], worktree, repo, **GATED).out

    def test_nothing_is_written(self, worktree: Path, repo: FakeGit) -> None:
        before = repo.head(worktree).sha
        complete(worktree, repo)
        assert repo.head(worktree).sha == before


def test_a_complete_of_a_task_whose_check_passes_completes_it(repo: FakeGit) -> None:
    worktree = started_task(repo, "true")
    assert complete(worktree, repo).status == 0
