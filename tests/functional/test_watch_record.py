"""The criterion of S-0201: a frame of `fgraph watch` names the record it reads under its head.

Run end to end through `run` on a record in a temporary directory, and in a worktree of a checkout
of main on the fake of the port of git, tests/functional/fake_git.py; no git process is started
(F-0047#1). In a worktree the line names the record of main, the `.fgraph` the run reads.
`fgraph status` and `fgraph context` print no such line.
"""

from collections.abc import Callable, Sequence
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest

from flowgraph.cli import open_files, read_config, run
from tests.functional.command import Outcome, fgraph
from tests.functional.fake_git import FakeGit

pytestmark = pytest.mark.functional

START = datetime(2026, 1, 1, tzinfo=UTC)
LATER = START + timedelta(hours=1, seconds=9)
CRITERION = ("--given", "a state", "--when", "an action", "--then", "another")
DEVELOPMENT_ON = "[development]\nenabled = true\n"
FIRST = Path("project.worktrees") / "S-0001-title-1"


def watching(argv: Sequence[str], cwd: Path, now: Callable[[], datetime]) -> Outcome:
    """Run the command in cwd on the files of `.fgraph/`, its clock the callable now."""
    return fgraph(
        argv,
        cwd,
        now=now,
        wait=lambda _: None,
        width=lambda: None,
        height=lambda: None,
    )


def at(moment: datetime) -> Callable[[], datetime]:
    """A clock that always gives that time."""
    return lambda: moment


@pytest.fixture
def plain(tmp_path: Path) -> Path:
    """A record in tmp_path with one Story in Backlog."""
    watching(["add", "story", "title 1", *CRITERION], tmp_path, at(START))
    return tmp_path


def red_fails(command: str, directory: Path) -> int:
    """The red runner of the test: its check fails before any work, so a start warns of none."""
    return 1


def run_fake(argv: Sequence[str], cwd: Path, repo: FakeGit) -> Outcome:
    """Run the command in cwd on its files and the fake git of the repository."""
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
        run_red=red_fails,
        open_git=repo.open_git,
        load_config=read_config,
    )
    return Outcome(status, "".join(out), "".join(err))


@pytest.fixture
def worktree(tmp_path: Path) -> Path:
    """The checkout of main with S-0001 started in its worktree; the worktree's path."""
    repo = FakeGit(tmp_path / "project")
    path = repo.checkout
    (path / ".fgraph").mkdir()
    (path / ".fgraph" / "config.toml").write_text(DEVELOPMENT_ON, encoding="utf-8")
    repo.commit_all(path, "chore: turn the development on")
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
        run_fake(argv, path, repo)
    run_fake(["start", "T-0001"], tmp_path / FIRST, repo)
    return tmp_path / FIRST


def test_the_second_line_of_a_frame_names_the_record(plain: Path) -> None:
    out = watching(["watch", "--count", "1"], plain, at(LATER)).out
    assert out.splitlines()[1] == f"record: {plain / '.fgraph'}"


def test_every_frame_of_a_watch_names_the_record(plain: Path) -> None:
    out = watching(["watch", "--count", "2"], plain, at(LATER)).out
    lines = [line for line in out.splitlines() if line.startswith("record: ")]
    assert lines == [f"record: {plain / '.fgraph'}"] * 2


def test_in_a_worktree_the_frame_names_the_record_it_reads(worktree: Path) -> None:
    out = watching(["watch", "--count", "1"], worktree, at(LATER)).out
    assert out.splitlines()[1] == f"record: {worktree / '.fgraph'}"


def test_status_prints_no_line_naming_a_record(plain: Path) -> None:
    out = watching(["status"], plain, at(LATER)).out
    assert not any(line.startswith("record: ") for line in out.splitlines())


def test_context_prints_no_line_naming_a_record(plain: Path) -> None:
    out = watching(["context"], plain, at(LATER)).out
    assert not any(line.startswith("record: ") for line in out.splitlines())


def test_the_first_line_of_a_frame_still_ends_with_the_time(plain: Path) -> None:
    first = watching(["watch", "--count", "1"], plain, at(LATER)).out.splitlines()[0]
    assert first.endswith("+00:00")
