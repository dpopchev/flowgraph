"""The gate of the last commit asks nothing for a Task of a blocked work item (U-0126).

Run end to end in process through `run` on the fake git of tests/functional/fake_git.py; the gate
is a fake that records the directories it was asked in, and the check of the Task is green. No git
process and no gate process is started (F-0047#1).
"""

from collections.abc import Sequence
from pathlib import Path

import pytest

from tests.functional.command import Outcome, fgraph_on_fake
from tests.functional.fake_git import FakeGit

pytestmark = pytest.mark.functional

CRITERION = ("--given", "a state", "--when", "an action", "--then", "another")
ADD_STORY = ["add", "story", "Raise the Stories fgraph lists from 0 to 1", *CRITERION]
ON = '[development]\nenabled = true\ngate = "make check"\n'
NOT_STARTED = (
    "fgraph: error: T-0001 is not started: fgraph commit commits the work of the Task started"
)
BLOCK = ["block", "S-0001", "--reason", "a question", "--waiting-on", "coordinator"]
COMMIT = ["commit", "T-0001", "--message", "feat: write"]


class Gate:
    """A fake gate: the directories it was asked in, and the statuses it exits with in turn."""

    def __init__(self, *statuses: int) -> None:
        self.statuses = list(statuses)
        self.asked: list[Path] = []

    def __call__(self, command: str, directory: Path) -> int:
        """Record the call; the next status, 0 once they are all given."""
        self.asked.append(directory)
        return self.statuses.pop(0) if self.statuses else 0


def planned(tmp_path: Path) -> tuple[FakeGit, Path]:
    """The repository with S-0001 started and its one Task added; it and the worktree."""
    repo = FakeGit(tmp_path / "project")
    checkout = repo.checkout
    (checkout / ".fgraph").mkdir()
    (checkout / ".fgraph" / "config.toml").write_text(ON, encoding="utf-8")
    repo.commit_all(checkout, "chore: turn the development on")
    add_task = [
        *("add", "task", "write work 1", "--parent", "S-0001"),
        *("--output", "changed: work1.txt", "--check", "test -f work1.txt"),
    ]
    argv_list = (ADD_STORY, add_task, ["start", "S-0001"])
    for argv in argv_list:
        assert fgraph_on_fake(argv, checkout, repo, run_check=lambda c, d: 0).status == 0
    return repo, tmp_path / "project.worktrees" / "S-0001-raise-the-stories-fgraph"


def run(argv: Sequence[str], cwd: Path, repo: FakeGit, gate: Gate) -> Outcome:
    """Run the command in cwd, its check green, its gate the fake."""
    return fgraph_on_fake(argv, cwd, repo, run_check=lambda c, d: 0, run_gate=gate)


def blocked_commit(tmp_path: Path) -> tuple[Outcome, Gate]:
    """Start the Task, write its file, block the work item, then commit the Task."""
    repo, worktree = planned(tmp_path)
    gate = Gate()
    run(["start", "T-0001"], worktree, repo, gate)
    (worktree / "work1.txt").write_text("work 1\n", encoding="utf-8")
    assert run(BLOCK, worktree, repo, gate).status == 0
    return run(COMMIT, worktree, repo, gate), gate


def test_a_commit_on_a_blocked_work_item_is_refused_as_not_started(tmp_path: Path) -> None:
    outcome, _ = blocked_commit(tmp_path)
    assert (outcome.status, outcome.err.splitlines()[-1:]) == (2, [NOT_STARTED])


def test_a_commit_on_a_blocked_work_item_asks_no_gate(tmp_path: Path) -> None:
    _, gate = blocked_commit(tmp_path)
    assert gate.asked == []
