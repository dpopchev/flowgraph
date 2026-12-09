"""The criterion of B-0083: fgraph brief --not-named lists exactly the files fgraph commit refuses.

Run end to end through `run` on the fake of the port of git, tests/functional/fake_git.py; no git
process is started (F-0047#1). The
Task is started in the worktree of its Story, where its work is.
"""

from collections.abc import Sequence
from datetime import UTC, datetime
from pathlib import Path
from typing import Unpack

import pytest

from tests.functional.command import Effects, Outcome, fgraph_on_fake
from tests.functional.fake_git import FakeGit

pytestmark = pytest.mark.functional

UNCHECKED: Effects = {"run_check": lambda command, directory: 0}

NOW = datetime(2026, 1, 1, tzinfo=UTC)
CRITERION = ("--given", "a state", "--when", "an action", "--then", "another")
TITLE = "Raise the Stories fgraph lists from 0 to 1"
ADD_STORY = ["add", "story", TITLE, *CRITERION]
WORKTREE = Path("project.worktrees") / "S-0001-raise-the-stories-fgraph"
ON = "[development]\nenabled = true\n"
NAMES = "its brief does not name "


def fgraph(argv: Sequence[str], cwd: Path, repo: FakeGit, **effects: Unpack[Effects]) -> Outcome:
    """Run the command in cwd on the repository of the test, given those effects."""
    return fgraph_on_fake(argv, cwd, repo, **effects)


@pytest.fixture
def repo(tmp_path: Path) -> FakeGit:
    """The repository of the test, its checkout of main at tmp_path / "project"."""
    return FakeGit(tmp_path / "project")


def started_task(
    tmp_path: Path,
    output: str,
    repo: FakeGit,
    *,
    title: str = "a title",
    description: str = "",
) -> Path:
    """The worktree of a started Story whose T-0001 has the three texts."""
    checkout = tmp_path / "project"
    record = checkout / ".fgraph"
    record.mkdir(parents=True)
    (record / "config.toml").write_text(ON, encoding="utf-8")
    repo.commit_all(checkout, "chore: turn the development on")
    add_task = ["add", "task", title, "--parent", "S-0001", "--output", output, "--check", "true"]
    if description.strip():
        add_task += ["--description", description]
    for argv in (ADD_STORY, add_task, ["start", "S-0001"]):
        fgraph(argv, checkout, repo)
    worktree = tmp_path / WORKTREE
    fgraph(["start", "T-0001"], worktree, repo)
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


def test_the_files_brief_not_named_lists_are_the_files_the_commit_refuses(
    tmp_path: Path,
    repo: FakeGit,
) -> None:
    worktree = started_task(
        tmp_path,
        "changed: item/commands.py",
        repo,
        description="One file src/flowgraph/item/named.py. Out of bounds: every file but those.",
    )
    changed(
        worktree,
        "src/flowgraph/item/commands.py",
        "src/flowgraph/item/named.py",
        "src/flowgraph/feature/other.py",
    )
    listed = fgraph(["brief", "S-0001", "--not-named"], worktree, repo).out.splitlines()
    refused = refused_files(
        fgraph(["commit", "T-0001", "--message", "feat: x"], worktree, repo, **UNCHECKED)
    )
    assert listed == refused
