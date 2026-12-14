"""The criterion of the sha: a Task completes only at a commit that changes a file its brief names.

Run end to end through `run` on the fake of the port of git, tests/functional/fake_git.py; no git
process is started (F-0047#1). With the development on, `fgraph complete` of a Task at a commit
that changes none of the files its brief names is refused (B-0135).
"""

from collections.abc import Sequence
from pathlib import Path
from typing import Unpack

import pytest

from flowgraph.cli import run_gate
from tests.functional.command import Effects, Outcome, fgraph_on_fake
from tests.functional.fake_git import FakeGit

pytestmark = pytest.mark.functional

GATED: Effects = {"run_gate": run_gate, "run_check": run_gate}

CRITERION = ("--given", "a state", "--when", "an action", "--then", "another")
TITLE = "Raise the Stories fgraph lists from 0 to 1"
ADD_STORY = ["add", "story", TITLE, *CRITERION]
WORKTREE = Path("project.worktrees") / "S-0001-raise-the-stories-fgraph"
ON = "[development]\nenabled = true\n"
LINE = (
    "fgraph: error: T-0001 cannot complete: the commit {sha} changes none of the files its brief"
    " names; its brief reads as paths: src/named.py"
)


def fgraph(argv: Sequence[str], cwd: Path, repo: FakeGit, **effects: Unpack[Effects]) -> Outcome:
    """Run the command in cwd on the repository of the test, given those effects."""
    return fgraph_on_fake(argv, cwd, repo, **effects)


@pytest.fixture
def repo(tmp_path: Path) -> FakeGit:
    """The repository of the test, its checkout of main at tmp_path / "project"."""
    return FakeGit(tmp_path / "project")


def add_task(output: str) -> list[str]:
    """The argv that adds T-0001 under S-0001, with the output given and the check true."""
    return ["add", "task", "a title", "--parent", "S-0001", "--output", output, "--check", "true"]


def started_task(repo: FakeGit, output: str) -> Path:
    """The worktree of a started Story that holds T-0001, started, with the output given."""
    checkout = repo.checkout
    record = checkout / ".fgraph"
    record.mkdir(parents=True)
    (record / "config.toml").write_text(ON, encoding="utf-8")
    repo.commit_all(checkout, "chore: turn the development on")
    for argv in (ADD_STORY, add_task(output), ["start", "S-0001"]):
        fgraph(argv, checkout, repo, **GATED)
    worktree = checkout.parent / WORKTREE
    fgraph(["start", "T-0001"], worktree, repo, **GATED)
    return worktree


def committed(where: Path, repo: FakeGit, *names: str) -> str:
    """Write each file in where, commit them together and give the sha of that commit."""
    for name in names:
        (where / name).parent.mkdir(parents=True, exist_ok=True)
        (where / name).write_text("text\n", encoding="utf-8")
    return repo.commit_all(where, "feat: change the files", *names)


def complete(where: Path, repo: FakeGit, sha: str) -> Outcome:
    """Complete T-0001 in where at the commit given."""
    return fgraph(["complete", "T-0001", "--commit", sha], where, repo, **GATED)


class TestATaskCompletedAtACommitThatChangesNoFileItsBriefNames:
    @pytest.fixture
    def worktree(self, repo: FakeGit) -> Path:
        return started_task(repo, "changed: src/named.py")

    def test_complete_exits_with_two_and_names_the_commit(
        self, worktree: Path, repo: FakeGit
    ) -> None:
        sha = repo.head(worktree).sha
        refused = complete(worktree, repo, sha)
        assert (refused.status, refused.err.splitlines()[-1:]) == (2, [LINE.format(sha=sha)])

    def test_the_task_stays_started(self, worktree: Path, repo: FakeGit) -> None:
        complete(worktree, repo, repo.head(worktree).sha)
        status = fgraph(["status"], worktree, repo, **GATED).out
        assert f"  S-0001  0/1 T  {TITLE}\n" in status


def test_a_commit_of_the_named_file_is_completed(repo: FakeGit) -> None:
    worktree = started_task(repo, "changed: src/named.py")
    sha = committed(worktree, repo, "src/named.py")
    assert complete(worktree, repo, sha).status == 0


def test_a_brief_that_names_no_file_is_completed_at_a_record_commit(repo: FakeGit) -> None:
    worktree = started_task(repo, "an output")
    assert complete(worktree, repo, repo.head(worktree).sha).status == 0
