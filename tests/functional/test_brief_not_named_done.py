"""The criterion of B-0059: --not-named with no started Task lists the files no Task names.

Run end to end through `run` on the fake of the port of git, tests/functional/fake_git.py; no git
process is started (F-0047#1). The check of a Task is run by a shell.
"""

import subprocess
from collections.abc import Sequence
from datetime import UTC, datetime
from pathlib import Path

import pytest

from flowgraph.cli import run_quiet
from tests.functional.command import Outcome, fgraph_on_fake
from tests.functional.fake_git import FakeGit

pytestmark = pytest.mark.functional

NOW = datetime(2026, 1, 1, tzinfo=UTC)
CRITERION = ("--given", "a state", "--when", "an action", "--then", "another")
TITLE = "Raise the Stories fgraph lists from 0 to 1"
ADD_STORY = ["add", "story", TITLE, *CRITERION]
WORKTREE = Path("project.worktrees") / "S-0001-raise-the-stories-fgraph"
ON = "[development]\nenabled = true\n"


def checking(argv: Sequence[str], cwd: Path, repo: FakeGit) -> Outcome:
    """Run the command in cwd on its files and the fake git, the check run by shell_check."""
    return fgraph_on_fake(argv, cwd, repo, run_check=shell_check, run_red=run_quiet)


@pytest.fixture
def repo(tmp_path: Path) -> FakeGit:
    """The repository of the test, its checkout of main at tmp_path / "project"."""
    return FakeGit(tmp_path / "project")


def shell_check(command: str, directory: Path) -> int:
    """The exit status of the check command run by a shell in directory."""
    return subprocess.run(command, shell=True, cwd=directory, check=False).returncode


def write(where: Path, *names: str) -> None:
    """Write each file with a change and a newline, its parents made; commit nothing."""
    for name in names:
        (where / name).parent.mkdir(parents=True, exist_ok=True)
        (where / name).write_text("a change\n", encoding="utf-8")


def worktree_of(tmp_path: Path, outputs: Sequence[str], repo: FakeGit) -> Path:
    """The worktree of a started Story with one backlog Task per output, T-0001 the first."""
    checkout = repo.checkout
    record = checkout / ".fgraph"
    record.mkdir(parents=True)
    (record / "config.toml").write_text(ON, encoding="utf-8")
    repo.commit_all(checkout, "chore: turn the development on")
    checking(ADD_STORY, checkout, repo)
    for output in outputs:
        task = ["add", "task", "a title", "--parent", "S-0001", "--output", output]
        checking([*task, "--check", f"test -e {output.removeprefix('changed: ')}"], checkout, repo)
    checking(["start", "S-0001"], checkout, repo)
    return tmp_path / WORKTREE


def completed(worktree: Path, repo: FakeGit, task: str, *names: str) -> None:
    """Start the Task, write and commit its files through fgraph, complete it at that commit."""
    checking(["start", task], worktree, repo)
    write(worktree, *names)
    committed = checking(["commit", task, "--message", "feat: add the output"], worktree, repo)
    checking(["complete", task, "--commit", committed.out.split()[-1]], worktree, repo)


def not_named(cwd: Path, repo: FakeGit) -> Outcome:
    """The outcome of fgraph brief S-0001 --not-named, run in cwd."""
    return checking(["brief", "S-0001", "--not-named"], cwd, repo)


def test_every_task_completed_a_file_committed_that_no_task_names_is_listed(
    tmp_path: Path,
    repo: FakeGit,
) -> None:
    worktree = worktree_of(tmp_path, ["changed: src/named.py"], repo)
    completed(worktree, repo, "T-0001", "src/named.py")
    write(worktree, "other.txt")
    repo.commit_all(worktree, "chore: add a stray", "other.txt")
    listed = not_named(worktree, repo)
    assert (listed.status, listed.out) == (0, "other.txt\n")


def test_every_task_completed_every_file_named_lists_nothing(tmp_path: Path, repo: FakeGit) -> None:
    worktree = worktree_of(tmp_path, ["changed: src/named.py"], repo)
    completed(worktree, repo, "T-0001", "src/named.py")
    listed = not_named(worktree, repo)
    assert (listed.status, listed.out) == (0, "")


def test_between_two_tasks_a_file_committed_that_no_task_names_is_listed(
    tmp_path: Path,
    repo: FakeGit,
) -> None:
    worktree = worktree_of(tmp_path, ["changed: src/named.py", "changed: src/later.py"], repo)
    completed(worktree, repo, "T-0001", "src/named.py")
    write(worktree, "other.txt")
    repo.commit_all(worktree, "chore: add a stray", "other.txt")
    listed = not_named(worktree, repo)
    assert (listed.status, listed.out) == (0, "other.txt\n")
