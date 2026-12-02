"""The criterion of the sync: with no gate set, a landing is refused for a branch behind main.

A branch that lacks a commit of main changing a file outside the record is refused before
anything is merged, naming fgraph sync; a branch behind main by the record alone, and a landing
with a gate set, go on. Run end to end through `run` on a real git repository in a temporary
directory, never a faked git; the identity of its commits comes from the environment and no git
config is read.
"""

import subprocess
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

import pytest

from flowgraph.cli import open_files, open_git, read_config, run, run_gate

pytestmark = pytest.mark.functional

XFAIL = pytest.mark.xfail(
    strict=True, reason="S-0169: a branch that lacks what main changed is landed unchecked"
)
NOW = datetime(2026, 1, 1, tzinfo=UTC)
CRITERION = ("--given", "a state", "--when", "an action", "--then", "another")
ENABLED = "[development]\nenabled = true\n"
GATED = '[development]\nenabled = true\ngate = "true"\n'
ADD_FIRST = ["add", "story", "Raise the Stories fgraph lists from 0 to 1", *CRITERION]
ADD_FIRST_TASK = [
    "add",
    "task",
    "the task of a.txt",
    "--parent",
    "S-0001",
    "--output",
    "a.txt",
    "--check",
    "true",
]
ADD_SECOND = ["add", "story", "another title", *CRITERION]
ADD_SECOND_TASK = [
    "add",
    "task",
    "the task of b.txt",
    "--parent",
    "S-0002",
    "--output",
    "b.txt",
    "--check",
    "true",
]
LAND_FIRST = ["land", "S-0001", "--message", "feat: land the first Story"]
LAND_SECOND = ["land", "S-0002", "--message", "feat: land another Story"]
FIRST = Path("project.worktrees") / "S-0001-raise-the-stories-fgraph"
SECOND = Path("project.worktrees") / "S-0002-another-title"
REFUSAL = (
    "fgraph: error: S-0002 cannot land: its branch lacks what main changed"
    " since outside the record: run fgraph sync in {worktree} first"
)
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
        run_check=lambda command, directory: 0,
        run_gate=run_gate,
    )
    return Outcome(status, "".join(out), "".join(err))


def git(cwd: Path, *args: str) -> str:
    """The output of the git command run in cwd, stripped; fails the test on a non-zero exit."""
    done = subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True, text=True)
    return done.stdout.strip()


def enable_development(project: Path, config: str) -> None:
    """Write the config of the record of the project: the development on, with its gate or none."""
    record = project / ".fgraph"
    record.mkdir()
    (record / "config.toml").write_text(config, encoding="utf-8")


@pytest.fixture(autouse=True)
def environment(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """The identity of every commit from the environment, and no git config of the machine."""
    for name, value in IDENTITY.items():
        monkeypatch.setenv(name, value)
    empty = tmp_path / "gitconfig"
    empty.touch()
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", str(empty))
    monkeypatch.setenv("GIT_CONFIG_NOSYSTEM", "1")


def repository(tmp_path: Path, config: str) -> Path:
    """The checkout of main of a repository holding S-0001 with its Task, started on its branch."""
    checkout = tmp_path / "project"
    checkout.mkdir()
    git(checkout, "init", "--quiet", "--initial-branch", "main")
    enable_development(checkout, config)
    git(checkout, "add", ".fgraph/config.toml")
    git(checkout, "commit", "--quiet", "--message", "chore: turn the development on")
    for argv in (ADD_FIRST, ADD_FIRST_TASK, ["start", "S-0001"]):
        fgraph(argv, checkout)
    return checkout


def finish(worktree: Path, task: str, name: str) -> None:
    """Start the Task in its worktree, commit its file there and complete it at that commit."""
    fgraph(["start", task], worktree)
    (worktree / name).write_text(f"the work of {task}\n", encoding="utf-8")
    git(worktree, "add", name)
    git(worktree, "commit", "--quiet", "--message", f"feat: do the work of {task}")
    fgraph(["complete", task, "--commit", git(worktree, "rev-parse", "HEAD")], worktree)


def behind_main(tmp_path: Path, config: str = ENABLED) -> Path:
    """The checkout of main after S-0001 landed, S-0002 started before it on a branch behind it."""
    checkout = repository(tmp_path, config)
    fgraph(ADD_SECOND, checkout)
    fgraph(ADD_SECOND_TASK, checkout)
    fgraph(["start", "S-0002"], checkout)
    finish(tmp_path / FIRST, "T-0001", "a.txt")
    finish(tmp_path / SECOND, "T-0002", "b.txt")
    fgraph(LAND_FIRST, checkout)
    return checkout


@pytest.fixture
def behind(tmp_path: Path) -> Path:
    """The checkout of main, which holds the work of S-0001 that the branch of S-0002 lacks."""
    return behind_main(tmp_path)


@pytest.fixture
def refused(behind: Path) -> tuple[Outcome, str]:
    before = git(behind, "rev-parse", "HEAD")
    return fgraph(LAND_SECOND, behind), before


@XFAIL
class TestABranchThatLacksWhatMainChanged:
    def test_land_exits_with_two(self, refused: tuple[Outcome, str]) -> None:
        assert refused[0].status == 2

    def test_land_names_the_sync_run_in_its_worktree(
        self, refused: tuple[Outcome, str], tmp_path: Path
    ) -> None:
        assert refused[0].err.splitlines()[-1:] == [REFUSAL.format(worktree=tmp_path / SECOND)]

    def test_main_is_left_where_it_was(self, refused: tuple[Outcome, str], behind: Path) -> None:
        assert git(behind, "rev-parse", "HEAD") == refused[1]


class TestABranchBehindMainAfterASync:
    def test_land_exits_with_zero(self, behind: Path, tmp_path: Path) -> None:
        fgraph(["sync"], tmp_path / SECOND)
        assert fgraph(LAND_SECOND, behind).status == 0


def test_a_branch_behind_main_by_the_record_alone_lands(tmp_path: Path) -> None:
    checkout = repository(tmp_path, ENABLED)
    finish(tmp_path / FIRST, "T-0001", "a.txt")
    fgraph(ADD_SECOND, checkout)
    assert fgraph(LAND_FIRST, checkout).status == 0


def test_a_branch_behind_main_lands_with_a_gate_set(tmp_path: Path) -> None:
    assert fgraph(LAND_SECOND, behind_main(tmp_path, GATED)).status == 0
