"""The criterion of a guard: a Task added with --guard is completed and named a guard.

Run end to end through `run` on a real git repository in a temporary directory, never a faked
git; the identity of its commits comes from the environment and no git config is read. The
Task is started and completed in the worktree of its Story, where its work is.
"""

import json
import subprocess
import tomllib
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import pytest

from flowgraph.cli import open_files, open_git, read_config, run, run_gate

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
XFAIL = pytest.mark.xfail(strict=True, reason="S-0190: fgraph add task takes no --guard")


@dataclass(frozen=True)
class Outcome:
    """What one run of the command left: its exit status, its output and its error output."""

    status: int
    out: str
    err: str


@dataclass(frozen=True)
class Guarded:
    """What a guard Task left, step by step, from its add to its complete."""

    added: Outcome
    shown: str
    shown_json: dict[str, Any]
    briefed: dict[str, Any]
    before: dict[str, Any]
    sha: str
    completed: Outcome
    after: dict[str, Any]


def fgraph(argv: Sequence[str], cwd: Path) -> Outcome:
    """Run the command in cwd, whose record is `.fgraph/`, on its files and the real git.

    An argument argparse refuses exits the parser, kept here as the status it exits with; a
    directory a failed step never made runs nothing, so the steps after it run to their end.
    """
    if not cwd.is_dir():
        return Outcome(2, "", "")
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
            run_gate=run_gate,
            run_check=run_gate,
        )
    except SystemExit as refused:
        status = refused.code if isinstance(refused.code, int) else 2
    return Outcome(status, "".join(out), "".join(err))


def git(cwd: Path, *args: str) -> str:
    """The output of the git command run in cwd, stripped; fails the test on a non-zero exit."""
    done = subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True, text=True)
    return done.stdout.strip()


def started_task(tmp_path: Path, *extra: str) -> tuple[Path, Outcome]:
    """The worktree of a started Story that holds T-0001, started; with the outcome of its add."""
    checkout = tmp_path / "project"
    record = checkout / ".fgraph"
    record.mkdir(parents=True)
    git(checkout, "init", "--quiet", "--initial-branch", "main")
    (record / "config.toml").write_text(ON, encoding="utf-8")
    git(checkout, "add", ".fgraph/config.toml")
    git(checkout, "commit", "--quiet", "--message", "chore: turn the development on")
    fgraph(ADD_STORY, checkout)
    add_task = ["add", "task", "a title", "--parent", "S-0001", "--output", "changed: work.txt"]
    added = fgraph([*add_task, "--check", "true", *extra], checkout)
    fgraph(["start", "S-0001"], checkout)
    worktree = tmp_path / WORKTREE
    fgraph(["start", "T-0001"], worktree)
    return worktree, added


def worked(worktree: Path) -> str:
    """Commit a work file through fgraph, whose subject cites T-0001; the sha of that commit.

    A worktree a failed step never made holds none, and its sha is empty.
    """
    if not worktree.is_dir():
        return ""
    (worktree / "work.txt").write_text("work\n", encoding="utf-8")
    fgraph(["commit", "T-0001", "--message", "feat: the work"], worktree)
    return git(worktree, "rev-parse", "HEAD")


def first_task(document: dict[str, Any]) -> dict[str, Any]:
    """The first Task of a JSON document, or an empty one when it lists none."""
    tasks = document.get("tasks") or [{}]
    return tasks[0]


def read_json(text: str) -> dict[str, Any]:
    """The JSON object in the text, or an empty one when a step before it printed none."""
    return json.loads(text) if text.strip() else {}


def task_table(worktree: Path) -> dict[str, Any]:
    """The table of the first Task in the file of S-0001, or an empty one when it has none."""
    path = worktree / ".fgraph" / "items" / "S-0001.toml"
    return first_task(tomllib.loads(path.read_text(encoding="utf-8")) if path.is_file() else {})


def listing(worktree: Path) -> tuple[str, dict[str, Any], dict[str, Any]]:
    """The text of show S-0001, its JSON and the JSON of the brief, read in the worktree."""
    shown = fgraph(["show", "S-0001"], worktree).out
    shown_json = read_json(fgraph(["show", "S-0001", "--format", "json"], worktree).out)
    briefed = read_json(fgraph(["brief", "S-0001", "--format", "json"], worktree).out)
    return shown, shown_json, briefed


@pytest.fixture(autouse=True)
def environment(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """The identity of every commit from the environment, and no git config of the machine."""
    for name, value in IDENTITY.items():
        monkeypatch.setenv(name, value)
    empty = tmp_path / "gitconfig"
    empty.touch()
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", str(empty))
    monkeypatch.setenv("GIT_CONFIG_NOSYSTEM", "1")


@pytest.fixture
def guarded(tmp_path: Path) -> Guarded:
    """T-0001 added with --guard, shown, read, worked on, completed and read again."""
    worktree, added = started_task(tmp_path, "--guard")
    shown, shown_json, briefed = listing(worktree)
    before = task_table(worktree)
    sha = worked(worktree)
    completed = fgraph(["complete", "T-0001", "--commit", sha], worktree)
    return Guarded(added, shown, shown_json, briefed, before, sha, completed, task_table(worktree))


@pytest.fixture
def plain(tmp_path: Path) -> tuple[Path, str, dict[str, Any]]:
    """T-0001 added without --guard: its worktree, the text of show and the table of the file."""
    worktree, _ = started_task(tmp_path)
    shown, _, _ = listing(worktree)
    return worktree, shown, task_table(worktree)


class TestATaskAddedWithGuard:
    @XFAIL
    def test_the_add_adds_the_task(self, guarded: Guarded) -> None:
        assert guarded.added.out == "added T-0001 to S-0001\n"

    @XFAIL
    def test_show_lists_guard_yes_under_the_task(self, guarded: Guarded) -> None:
        assert "    guard            yes\n" in guarded.shown

    @XFAIL
    def test_the_json_of_show_gives_guard_true(self, guarded: Guarded) -> None:
        assert first_task(guarded.shown_json).get("guard") is True

    @XFAIL
    def test_the_json_of_the_brief_gives_guard_true(self, guarded: Guarded) -> None:
        assert first_task(guarded.briefed).get("guard") is True

    @XFAIL
    def test_the_file_holds_guard_true_in_the_table_of_the_task(self, guarded: Guarded) -> None:
        assert guarded.before.get("guard") is True

    @XFAIL
    def test_complete_exits_0_at_the_work_commit(self, guarded: Guarded) -> None:
        said = f"completed T-0001 of S-0001 at {guarded.sha}\n"
        assert (guarded.completed.status, guarded.completed.out) == (0, said)

    @XFAIL
    def test_the_completed_task_still_holds_guard_true(self, guarded: Guarded) -> None:
        assert guarded.after.get("guard") is True


@XFAIL
def test_a_guard_with_no_check_is_refused_by_name(tmp_path: Path) -> None:
    checkout = tmp_path / "plain"
    checkout.mkdir()
    fgraph(ADD_STORY, checkout)
    argv = ["add", "task", "a title", "--parent", "S-0001", "--output", "an output", "--guard"]
    refused = fgraph(argv, checkout)
    said = "fgraph: error: a guard needs its check: --guard is given with --check COMMAND"
    assert (refused.status, refused.err.splitlines()[-1:]) == (2, [said])


class TestATaskAddedWithoutGuard:
    def test_show_lists_no_guard_line(self, plain: tuple[Path, str, dict[str, Any]]) -> None:
        _, shown, _ = plain
        assert not [line for line in shown.splitlines() if line.startswith("    guard")]

    def test_the_table_has_no_key_guard(self, plain: tuple[Path, str, dict[str, Any]]) -> None:
        _, _, table = plain
        assert "guard" not in table
