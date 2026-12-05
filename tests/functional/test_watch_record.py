"""The criterion of S-0201: a frame of `fgraph watch` names the record it reads under its head.

Run end to end through `run` on a record in a temporary directory, and in a real git worktree of
a checkout of main. In a worktree the line names the record of main, the `.fgraph` the run reads.
`fgraph status` and `fgraph context` print no such line.
"""

import subprocess
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest

from flowgraph.cli import open_files, open_git, read_config, run

pytestmark = pytest.mark.functional

START = datetime(2026, 1, 1, tzinfo=UTC)
LATER = START + timedelta(hours=1, seconds=9)
CRITERION = ("--given", "a state", "--when", "an action", "--then", "another")
DEVELOPMENT_ON = "[development]\nenabled = true\n"
IDENTITY = {
    "GIT_AUTHOR_NAME": "a developer",
    "GIT_AUTHOR_EMAIL": "developer@example.com",
    "GIT_COMMITTER_NAME": "a developer",
    "GIT_COMMITTER_EMAIL": "developer@example.com",
}
FIRST = Path("project.worktrees") / "S-0001-title-1"
XFAIL = pytest.mark.xfail(
    strict=True, reason="S-0201: a frame of watch does not say where the record is"
)


@dataclass(frozen=True)
class Outcome:
    """What one run of the command left: its exit status, its output and its error output."""

    status: int
    out: str
    err: str


def fgraph(argv: Sequence[str], cwd: Path, now: Callable[[], datetime]) -> Outcome:
    """Run the command in cwd on the files of `.fgraph/`, its clock the callable now."""
    (cwd / ".fgraph").mkdir(exist_ok=True)
    out: list[str] = []
    err: list[str] = []
    status = run(
        argv,
        cwd,
        Path.is_dir,
        out.append,
        err.append,
        open_store=open_files,
        open_git=lambda _: None,
        now=now,
        wait=lambda _: None,
        width=lambda: None,
        height=lambda: None,
    )
    return Outcome(status, "".join(out), "".join(err))


def at(moment: datetime) -> Callable[[], datetime]:
    """A clock that always gives that time."""
    return lambda: moment


@pytest.fixture
def plain(tmp_path: Path) -> Path:
    """A record in tmp_path with one Story in Backlog."""
    fgraph(["add", "story", "title 1", *CRITERION], tmp_path, at(START))
    return tmp_path


def git(cwd: Path, *args: str) -> str:
    """The output of the git command run in cwd, stripped; fails the test on a non-zero exit."""
    done = subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True, text=True)
    return done.stdout.strip()


@pytest.fixture(autouse=True)
def environment(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """The identity of every commit from the environment, and no git config of the machine."""
    for name, value in IDENTITY.items():
        monkeypatch.setenv(name, value)
    empty = tmp_path / "gitconfig"
    empty.touch()
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", str(empty))
    monkeypatch.setenv("GIT_CONFIG_NOSYSTEM", "1")


def run_git(argv: Sequence[str], cwd: Path) -> Outcome:
    """Run the command in cwd on its files and the real git."""
    out: list[str] = []
    err: list[str] = []
    status = run(
        argv,
        cwd,
        Path.is_dir,
        out.append,
        err.append,
        open_store=open_files,
        now=at(START),
        open_git=open_git,
        load_config=read_config,
    )
    return Outcome(status, "".join(out), "".join(err))


@pytest.fixture
def worktree(tmp_path: Path) -> Path:
    """The checkout of main with S-0001 started in its worktree; the worktree's path."""
    path = tmp_path / "project"
    path.mkdir()
    git(path, "init", "--quiet", "--initial-branch", "main")
    (path / ".fgraph").mkdir()
    (path / ".fgraph" / "config.toml").write_text(DEVELOPMENT_ON, encoding="utf-8")
    git(path, "add", ".fgraph/config.toml")
    git(path, "commit", "--quiet", "--message", "chore: turn the development on")
    for argv in (
        ["add", "story", "title 1", *CRITERION],
        [
            "add",
            "task",
            "a task title",
            "--parent",
            "S-0001",
            "--output",
            "an output",
            "--check",
            "make test",
        ],
        ["start", "S-0001"],
    ):
        run_git(argv, path)
    run_git(["start", "T-0001"], tmp_path / FIRST)
    return tmp_path / FIRST


@XFAIL
def test_the_second_line_of_a_frame_names_the_record(plain: Path) -> None:
    out = fgraph(["watch", "--count", "1"], plain, at(LATER)).out
    assert out.splitlines()[1] == f"record: {plain / '.fgraph'}"


@XFAIL
def test_every_frame_of_a_watch_names_the_record(plain: Path) -> None:
    out = fgraph(["watch", "--count", "2"], plain, at(LATER)).out
    lines = [line for line in out.splitlines() if line.startswith("record: ")]
    assert lines == [f"record: {plain / '.fgraph'}"] * 2


@XFAIL
def test_in_a_worktree_the_frame_names_the_record_of_main(worktree: Path, tmp_path: Path) -> None:
    checkout = tmp_path / "project"
    out = fgraph(["watch", "--count", "1"], worktree, at(LATER)).out
    assert out.splitlines()[1] == f"record: {checkout / '.fgraph'}"


def test_status_prints_no_line_naming_a_record(plain: Path) -> None:
    out = fgraph(["status"], plain, at(LATER)).out
    assert not any(line.startswith("record: ") for line in out.splitlines())


def test_context_prints_no_line_naming_a_record(plain: Path) -> None:
    out = fgraph(["context"], plain, at(LATER)).out
    assert not any(line.startswith("record: ") for line in out.splitlines())


def test_the_first_line_of_a_frame_still_ends_with_the_time(plain: Path) -> None:
    first = fgraph(["watch", "--count", "1"], plain, at(LATER)).out.splitlines()[0]
    assert first.endswith("+00:00")
