"""The criterion of S-0303: fgraph commit of the last open Task runs the gate first.

Run end to end in process through `run` on the fake git of tests/functional/fake_git.py; the gate
is a fake that records the directories it was asked in and exits with the statuses it is given, and
the check of the Task is green. No git process and no gate process is started (F-0047#1).
"""

from collections.abc import Sequence
from datetime import UTC, datetime
from pathlib import Path

import pytest

from tests.functional.command import Outcome, fgraph_on_fake
from tests.functional.fake_git import FakeGit

pytestmark = pytest.mark.functional

NOW = datetime(2026, 1, 1, tzinfo=UTC)
CRITERION = ("--given", "a state", "--when", "an action", "--then", "another")
ADD_STORY = ["add", "story", "Raise the Stories fgraph lists from 0 to 1", *CRITERION]
WORKTREE = Path("project.worktrees") / "S-0001-raise-the-stories-fgraph"
ON = '[development]\nenabled = true\ngate = "make check"\n'
REFUSAL = (
    "fgraph: error: T-0001 cannot commit: it is the last open Task of S-0001 and its gate "
    'development.gate = "make check" exited with status 3 -- nothing is committed'
)
MARK = pytest.mark.xfail(strict=True, reason="S-0303: the commit of the last Task runs no gate")


class Gate:
    """A fake gate: the directories it was asked in, and the statuses it exits with in turn."""

    def __init__(self, *statuses: int) -> None:
        self.statuses = list(statuses)
        self.asked: list[Path] = []

    def __call__(self, command: str, directory: Path) -> int:
        """Record the call; the next status, 0 once they are all given."""
        self.asked.append(directory)
        return self.statuses.pop(0) if self.statuses else 0


def add_task(n: int) -> list[str]:
    """The arguments that add the nth Task of S-0001, its output the file work<n>.txt."""
    return [
        *("add", "task", f"write work {n}", "--parent", "S-0001"),
        *("--output", f"changed: work{n}.txt", "--check", f"test -f work{n}.txt"),
    ]


def planned(tmp_path: Path, tasks: int) -> tuple[FakeGit, Path]:
    """The repository with S-0001 started and `tasks` Tasks added; it and the worktree."""
    repo = FakeGit(tmp_path / "project")
    checkout = repo.checkout
    (checkout / ".fgraph").mkdir()
    (checkout / ".fgraph" / "config.toml").write_text(ON, encoding="utf-8")
    repo.commit_all(checkout, "chore: turn the development on")
    for argv in (ADD_STORY, *(add_task(n) for n in range(1, tasks + 1)), ["start", "S-0001"]):
        assert fgraph_on_fake(argv, checkout, repo, run_check=lambda c, d: 0).status == 0
    return repo, tmp_path / WORKTREE


def run(argv: Sequence[str], cwd: Path, repo: FakeGit, gate: Gate) -> Outcome:
    """Run the command in cwd, its check green, its gate the fake."""
    return fgraph_on_fake(argv, cwd, repo, run_check=lambda c, d: 0, run_gate=gate)


def work(worktree: Path, n: int) -> None:
    """Write the file the nth Task names, in the worktree."""
    (worktree / f"work{n}.txt").write_text(f"work {n}\n", encoding="utf-8")


@MARK
def test_a_failing_gate_refuses_the_commit_of_the_last_task(tmp_path: Path) -> None:
    repo, worktree = planned(tmp_path, 1)
    gate = Gate(3)
    run(["start", "T-0001"], worktree, repo, gate)
    work(worktree, 1)
    head = repo.head(worktree).sha
    done = run(["commit", "T-0001", "--message", "feat: write"], worktree, repo, gate)
    assert (done.status, done.err.splitlines()[-1:], repo.head(worktree).sha) == (
        2,
        [REFUSAL],
        head,
    )


@MARK
def test_the_same_command_commits_once_the_gate_passes(tmp_path: Path) -> None:
    repo, worktree = planned(tmp_path, 1)
    gate = Gate(1, 0)
    run(["start", "T-0001"], worktree, repo, gate)
    work(worktree, 1)
    argv = ["commit", "T-0001", "--message", "feat: write"]
    statuses = (run(argv, worktree, repo, gate).status, run(argv, worktree, repo, gate).status)
    assert (statuses, gate.asked) == ((2, 0), [worktree, worktree])


@MARK
def test_a_task_that_is_not_the_last_open_one_asks_no_gate(tmp_path: Path) -> None:
    repo, worktree = planned(tmp_path, 2)
    gate = Gate()
    run(["start", "T-0001"], worktree, repo, gate)
    work(worktree, 1)
    first = run(["commit", "T-0001", "--message", "feat: one"], worktree, repo, gate)
    sha = repo.head(worktree).sha
    run(["complete", "T-0001", "--commit", sha], worktree, repo, gate)
    run(["start", "T-0002"], worktree, repo, gate)
    work(worktree, 2)
    asked_first = len(gate.asked)
    run(["commit", "T-0002", "--message", "feat: two"], worktree, repo, gate)
    assert (first.status, asked_first, len(gate.asked)) == (0, 0, 1)
