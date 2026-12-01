"""The criterion of S-0189: fgraph scope PATH answers by its exit status whether the brief names it.

Run end to end through `run` on a real git repository in a temporary directory, never a faked
git; the identity of its commits comes from the environment and no git config is read. The
Task is started in the worktree of its Story, where its work is; under the trunk, in the checkout.
"""

import subprocess
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

import pytest

from flowgraph.cli import open_files, open_git, read_config, run

pytestmark = pytest.mark.functional

XFAIL = pytest.mark.xfail(strict=True, reason="S-0189: fgraph has no scope command")
NOW = datetime(2026, 1, 1, tzinfo=UTC)
CRITERION = ("--given", "a state", "--when", "an action", "--then", "another")
TITLE = "Raise the Stories fgraph lists from 0 to 1"
ADD_STORY = ["add", "story", TITLE, *CRITERION]
ADD_TASK = [
    *("add", "task", "a title", "--parent", "S-0001"),
    *("--output", "changed: src/named.py", "--check", "true"),
]
WORKTREE = Path("project.worktrees") / "S-0001-raise-the-stories-fgraph"
ON = "[development]\nenabled = true\n"
TRUNK = '[development]\nenabled = true\nmode = "trunk"\n'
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
    except SystemExit as refused:  # argparse refuses a command it does not know, before the run
        status = int(str(refused.code))
    return Outcome(status, "".join(out), "".join(err))


def git(cwd: Path, *args: str) -> str:
    """The output of the git command run in cwd, stripped; fails the test on a non-zero exit."""
    done = subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True, text=True)
    return done.stdout.strip()


def repository(tmp_path: Path, config: str) -> Path:
    """A git repository on main whose record holds that config.toml, committed."""
    checkout = tmp_path / "project"
    record = checkout / ".fgraph"
    record.mkdir(parents=True)
    git(checkout, "init", "--quiet", "--initial-branch", "main")
    (record / "config.toml").write_text(config, encoding="utf-8")
    git(checkout, "add", ".fgraph/config.toml")
    git(checkout, "commit", "--quiet", "--message", "chore: configure the record")
    return checkout


def started_task(tmp_path: Path, *, start_task: bool = True) -> Path:
    """The worktree of a started Story whose T-0001 names src/named.py, started when asked."""
    checkout = repository(tmp_path, ON)
    for argv in (ADD_STORY, ADD_TASK, ["start", "S-0001"]):
        fgraph(argv, checkout)
    worktree = tmp_path / WORKTREE
    if start_task:
        fgraph(["start", "T-0001"], worktree)
    return worktree


def trunk_task(tmp_path: Path) -> Path:
    """The checkout of a trunk record with S-0001 and its T-0001 started in it."""
    checkout = repository(tmp_path, TRUNK)
    for argv in (ADD_STORY, ADD_TASK, ["start", "S-0001"], ["start", "T-0001"]):
        fgraph(argv, checkout)
    return checkout


def scope(cwd: Path, path: str | Path) -> Outcome:
    """The outcome of fgraph scope with the path as typed, run in cwd."""
    return fgraph(["scope", str(path)], cwd)


@pytest.fixture(autouse=True)
def environment(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """The identity of every commit from the environment, and no git config of the machine."""
    for name, value in IDENTITY.items():
        monkeypatch.setenv(name, value)
    empty = tmp_path / "gitconfig"
    empty.touch()
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", str(empty))
    monkeypatch.setenv("GIT_CONFIG_NOSYSTEM", "1")


class TestAPathAskedInTheWorktreeOfAStartedTask:
    @pytest.fixture
    def worktree(self, tmp_path: Path) -> Path:
        return started_task(tmp_path)

    @XFAIL
    def test_a_path_the_task_names_is_in_and_says_nothing(self, worktree: Path) -> None:
        assert scope(worktree, "src/named.py") == Outcome(0, "", "")

    @XFAIL
    def test_a_path_the_task_does_not_name_is_out_with_one_line(self, worktree: Path) -> None:
        said = "fgraph: other.txt is out of the brief: T-0001 of S-0001 does not name it\n"
        assert scope(worktree, "other.txt") == Outcome(1, "", said)

    @XFAIL
    def test_run_on_main_the_absolute_path_of_a_named_file_of_the_worktree_is_in(
        self, worktree: Path, tmp_path: Path
    ) -> None:
        assert scope(tmp_path / "project", worktree / "src/named.py").status == 0

    @XFAIL
    def test_run_on_main_the_absolute_path_of_another_file_of_the_worktree_is_out(
        self, worktree: Path, tmp_path: Path
    ) -> None:
        assert scope(tmp_path / "project", worktree / "other.txt").status == 1

    @XFAIL
    def test_a_path_git_ignores_is_in(self, worktree: Path) -> None:
        (worktree / ".gitignore").write_text("local/\n", encoding="utf-8")
        assert scope(worktree, "local/notes.txt").status == 0

    @XFAIL
    def test_a_path_outside_the_repository_is_out(self, worktree: Path, tmp_path: Path) -> None:
        outside = scope(worktree, tmp_path / "outside.txt")
        ending = " is out of the brief: it is in no work tree of the repository\n"
        assert (outside.status, outside.err.endswith(ending)) == (1, True)

    def test_it_writes_nothing(self, worktree: Path) -> None:
        before = (git(worktree, "rev-parse", "HEAD"), git(worktree, "status", "--porcelain"))
        scope(worktree, "other.txt")
        assert (
            git(worktree, "rev-parse", "HEAD"),
            git(worktree, "status", "--porcelain"),
        ) == before


@XFAIL
def test_a_work_item_with_no_started_task_puts_every_path_out(tmp_path: Path) -> None:
    worktree = started_task(tmp_path, start_task=False)
    said = "fgraph: src/named.py is out of the brief: S-0001 has no started Task\n"
    assert scope(worktree, "src/named.py") == Outcome(1, "", said)


@XFAIL
def test_a_path_of_the_checkout_of_main_is_out_under_the_branch_mode(tmp_path: Path) -> None:
    started_task(tmp_path)
    said = (
        "fgraph: src/named.py is out of the brief: it is in the worktree of no started work item\n"
    )
    assert scope(tmp_path / "project", "src/named.py") == Outcome(1, "", said)


@XFAIL
def test_under_the_trunk_a_path_the_started_task_names_is_in(tmp_path: Path) -> None:
    assert scope(trunk_task(tmp_path), "src/named.py").status == 0


@XFAIL
def test_under_the_trunk_a_path_no_started_task_names_is_out(tmp_path: Path) -> None:
    said = "fgraph: other.txt is out of the brief: no started Task names it\n"
    assert scope(trunk_task(tmp_path), "other.txt") == Outcome(1, "", said)
