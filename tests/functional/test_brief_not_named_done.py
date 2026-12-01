"""The criterion of B-0059: --not-named with no started Task lists the files no Task names.

Run end to end through `run` on a real git repository in a temporary directory, never a faked
git; the identity of its commits comes from the environment and no git config is read. Each
case is a strict xfail until the source of B-0059 lands.
"""

import subprocess
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

import pytest

from flowgraph.cli import open_files, open_git, read_config, run

pytestmark = pytest.mark.functional

NOW = datetime(2026, 1, 1, tzinfo=UTC)
CRITERION = ("--given", "a state", "--when", "an action", "--then", "another")
TITLE = "Raise the Stories fgraph lists from 0 to 1"
ADD_STORY = ["add", "story", TITLE, *CRITERION]
WORKTREE = Path("project.worktrees") / "S-0001-raise-the-stories-fgraph"
ON = "[development]\nenabled = true\n"
IDENTITY = {
    "GIT_AUTHOR_NAME": "a developer",
    "GIT_AUTHOR_EMAIL": "developer@example.com",
    "GIT_COMMITTER_NAME": "a developer",
    "GIT_COMMITTER_EMAIL": "developer@example.com",
}
RED = pytest.mark.xfail(strict=True, reason="B-0059: --not-named is refused with no started Task")


@dataclass(frozen=True)
class Outcome:
    """What one run of the command left: its exit status, its output and its error output."""

    status: int
    out: str
    err: str


def fgraph(argv: Sequence[str], cwd: Path) -> Outcome:
    """Run the command in cwd, whose record is `.fgraph/`, on its files and the real git."""
    (cwd / ".fgraph").mkdir(exist_ok=True)
    out: list[str] = []
    err: list[str] = []
    try:
        status = run(
            argv,
            cwd,
            Path.is_dir,
            out.append,
            err.append,
            open_store=open_files,
            now=lambda: NOW,
            open_git=open_git,
            load_config=read_config,
            run_check=shell_check,
        )
    except SystemExit as refused:  # argparse refuses an option it does not know, before the run
        status = int(str(refused.code))
    return Outcome(status, "".join(out), "".join(err))


def shell_check(command: str, directory: Path) -> int:
    """The exit status of the check command run by a shell in directory."""
    return subprocess.run(command, shell=True, cwd=directory, check=False).returncode


def git(cwd: Path, *args: str) -> str:
    """The output of the git command run in cwd, stripped; fails the test on a non-zero exit."""
    done = subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True, text=True)
    return done.stdout.strip()


def write(where: Path, *names: str) -> None:
    """Write each file with a change and a newline, its parents made; commit nothing."""
    for name in names:
        (where / name).parent.mkdir(parents=True, exist_ok=True)
        (where / name).write_text("a change\n", encoding="utf-8")


def worktree_of(tmp_path: Path, outputs: Sequence[str]) -> Path:
    """The worktree of a started Story with one backlog Task per output, T-0001 the first."""
    checkout = tmp_path / "project"
    record = checkout / ".fgraph"
    record.mkdir(parents=True)
    git(checkout, "init", "--quiet", "--initial-branch", "main")
    (record / "config.toml").write_text(ON, encoding="utf-8")
    git(checkout, "add", ".fgraph/config.toml")
    git(checkout, "commit", "--quiet", "--message", "chore: turn the development on")
    fgraph(ADD_STORY, checkout)
    for output in outputs:
        task = ["add", "task", "a title", "--parent", "S-0001", "--output", output]
        fgraph([*task, "--check", f"test -e {output.removeprefix('changed: ')}"], checkout)
    fgraph(["start", "S-0001"], checkout)
    return tmp_path / WORKTREE


def completed(worktree: Path, task: str, *names: str) -> None:
    """Start the Task, write and commit its files through fgraph, complete it at that commit."""
    fgraph(["start", task], worktree)
    write(worktree, *names)
    committed = fgraph(["commit", task, "--message", "feat: add the output"], worktree)
    fgraph(["complete", task, "--commit", committed.out.split()[-1]], worktree)


def not_named(cwd: Path) -> Outcome:
    """The outcome of fgraph brief S-0001 --not-named, run in cwd."""
    return fgraph(["brief", "S-0001", "--not-named"], cwd)


@pytest.fixture(autouse=True)
def environment(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """The identity of every commit from the environment, and no git config of the machine."""
    for name, value in IDENTITY.items():
        monkeypatch.setenv(name, value)
    empty = tmp_path / "gitconfig"
    empty.touch()
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", str(empty))
    monkeypatch.setenv("GIT_CONFIG_NOSYSTEM", "1")


@RED
def test_every_task_completed_a_file_committed_that_no_task_names_is_listed(
    tmp_path: Path,
) -> None:
    worktree = worktree_of(tmp_path, ["changed: src/named.py"])
    completed(worktree, "T-0001", "src/named.py")
    write(worktree, "other.txt")
    git(worktree, "add", "other.txt")
    git(worktree, "commit", "--quiet", "--message", "chore: add a stray")
    listed = not_named(worktree)
    assert (listed.status, listed.out) == (0, "other.txt\n")


@RED
def test_every_task_completed_every_file_named_lists_nothing(tmp_path: Path) -> None:
    worktree = worktree_of(tmp_path, ["changed: src/named.py"])
    completed(worktree, "T-0001", "src/named.py")
    listed = not_named(worktree)
    assert (listed.status, listed.out) == (0, "")


@RED
def test_between_two_tasks_a_file_committed_that_no_task_names_is_listed(
    tmp_path: Path,
) -> None:
    worktree = worktree_of(tmp_path, ["changed: src/named.py", "changed: src/later.py"])
    completed(worktree, "T-0001", "src/named.py")
    write(worktree, "other.txt")
    git(worktree, "add", "other.txt")
    git(worktree, "commit", "--quiet", "--message", "chore: add a stray")
    listed = not_named(worktree)
    assert (listed.status, listed.out) == (0, "other.txt\n")
