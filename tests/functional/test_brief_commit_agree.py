"""The criterion of B-0083: fgraph brief --not-named lists exactly the files fgraph commit refuses.

Run end to end through `run` on a real git repository in a temporary directory, never a faked
git; the identity of its commits comes from the environment and no git config is read. The
Task is started in the worktree of its Story, where its work is.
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
NAMES = "its brief does not name "
IDENTITY = {
    "GIT_AUTHOR_NAME": "a developer",
    "GIT_AUTHOR_EMAIL": "developer@example.com",
    "GIT_COMMITTER_NAME": "a developer",
    "GIT_COMMITTER_EMAIL": "developer@example.com",
}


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
        )
    except SystemExit as refused:  # argparse refuses an option it does not know, before the run
        status = int(str(refused.code))
    return Outcome(status, "".join(out), "".join(err))


def git(cwd: Path, *args: str) -> str:
    """The output of the git command run in cwd, stripped; fails the test on a non-zero exit."""
    done = subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True, text=True)
    return done.stdout.strip()


def started_task(
    tmp_path: Path,
    output: str,
    *,
    title: str = "a title",
    description: str = "",
) -> Path:
    """The worktree of a started Story whose T-0001 has the three texts."""
    checkout = tmp_path / "project"
    record = checkout / ".fgraph"
    record.mkdir(parents=True)
    git(checkout, "init", "--quiet", "--initial-branch", "main")
    (record / "config.toml").write_text(ON, encoding="utf-8")
    git(checkout, "add", ".fgraph/config.toml")
    git(checkout, "commit", "--quiet", "--message", "chore: turn the development on")
    add_task = ["add", "task", title, "--parent", "S-0001", "--output", output, "--check", "true"]
    if description.strip():
        add_task += ["--description", description]
    for argv in (ADD_STORY, add_task, ["start", "S-0001"]):
        fgraph(argv, checkout)
    worktree = tmp_path / WORKTREE
    fgraph(["start", "T-0001"], worktree)
    return worktree


def changed(where: Path, *names: str) -> None:
    """Write each file with a change and a newline, its parents made; commit nothing."""
    for name in names:
        (where / name).parent.mkdir(parents=True, exist_ok=True)
        (where / name).write_text("a change\n", encoding="utf-8")


def refused_files(outcome: Outcome) -> list[str]:
    """The files the refusal of a commit names, in the order it names them."""
    line = outcome.err.splitlines()[-1]
    start = line.index(NAMES) + len(NAMES)
    end = line.index(" -- nothing is committed")
    return line[start:end].split(", ")


@pytest.fixture(autouse=True)
def environment(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """The identity of every commit from the environment, and no git config of the machine."""
    for name, value in IDENTITY.items():
        monkeypatch.setenv(name, value)
    empty = tmp_path / "gitconfig"
    empty.touch()
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", str(empty))
    monkeypatch.setenv("GIT_CONFIG_NOSYSTEM", "1")


def test_the_files_brief_not_named_lists_are_the_files_the_commit_refuses(
    tmp_path: Path,
) -> None:
    worktree = started_task(
        tmp_path,
        "changed: item/commands.py",
        description="One file src/flowgraph/item/named.py. Out of bounds: every file but those.",
    )
    changed(
        worktree,
        "src/flowgraph/item/commands.py",
        "src/flowgraph/item/named.py",
        "src/flowgraph/feature/other.py",
    )
    listed = fgraph(["brief", "S-0001", "--not-named"], worktree).out.splitlines()
    refused = refused_files(fgraph(["commit", "T-0001", "--message", "feat: x"], worktree))
    assert listed == refused
