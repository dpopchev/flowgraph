"""The criterion of the sync: with no gate set, a landing is refused for a branch behind main.

A branch that lacks a commit of main changing a file outside the record is refused before
anything is merged, naming fgraph sync; a branch behind main by the record alone, and a landing
with a gate set, go on. Run end to end through `run` on the fake of the port of git,
tests/functional/fake_git.py; no git process is started (F-0047#1).
"""

from collections.abc import Sequence
from datetime import UTC, datetime
from pathlib import Path
from typing import Unpack

import pytest

from flowgraph.cli import run_gate
from tests.functional.command import Effects, Outcome, fgraph_on_fake
from tests.functional.fake_git import FakeGit

pytestmark = pytest.mark.functional

LANDING: Effects = {"run_check": lambda command, directory: 0, "run_gate": run_gate}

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


def fgraph(argv: Sequence[str], cwd: Path, repo: FakeGit, **effects: Unpack[Effects]) -> Outcome:
    """Run the command in cwd on the repository of the test, given those effects."""
    return fgraph_on_fake(argv, cwd, repo, **effects)


def enable_development(project: Path, config: str) -> None:
    """Write the config of the record of the project: the development on, with its gate or none."""
    record = project / ".fgraph"
    record.mkdir()
    (record / "config.toml").write_text(config, encoding="utf-8")


def repository(tmp_path: Path, config: str) -> FakeGit:
    """The repository whose main holds S-0001 with its Task, started on its branch."""
    repo = FakeGit(tmp_path / "project")
    enable_development(repo.checkout, config)
    repo.commit_all(repo.checkout, "chore: turn the development on")
    for argv in (ADD_FIRST, ADD_FIRST_TASK, ["start", "S-0001"]):
        fgraph(argv, repo.checkout, repo, **LANDING)
    return repo


def finish(repo: FakeGit, worktree: Path, task: str, name: str) -> None:
    """Start the Task in its worktree, commit its file there and complete it at that commit."""
    fgraph(["start", task], worktree, repo, **LANDING)
    (worktree / name).write_text(f"the work of {task}\n", encoding="utf-8")
    done = repo.commit_all(worktree, f"feat: do the work of {task}")
    fgraph(["complete", task, "--commit", done], worktree, repo, **LANDING)


def behind_main(tmp_path: Path, config: str = ENABLED) -> FakeGit:
    """The repository whose main has S-0001 landed, S-0002 started before it on a branch behind."""
    repo = repository(tmp_path, config)
    checkout = repo.checkout
    fgraph(ADD_SECOND, checkout, repo, **LANDING)
    fgraph(ADD_SECOND_TASK, checkout, repo, **LANDING)
    fgraph(["start", "S-0002"], checkout, repo, **LANDING)
    finish(repo, tmp_path / FIRST, "T-0001", "a.txt")
    finish(repo, tmp_path / SECOND, "T-0002", "b.txt")
    fgraph(LAND_FIRST, checkout, repo, **LANDING)
    return repo


@pytest.fixture
def behind(tmp_path: Path) -> FakeGit:
    """The repository whose main holds the work of S-0001 that the branch of S-0002 lacks."""
    return behind_main(tmp_path)


@pytest.fixture
def refused(behind: FakeGit) -> tuple[Outcome, str]:
    before = behind.heads["main"]
    return fgraph(LAND_SECOND, behind.checkout, behind, **LANDING), before


class TestABranchThatLacksWhatMainChanged:
    def test_land_exits_with_two(self, refused: tuple[Outcome, str]) -> None:
        assert refused[0].status == 2

    def test_land_names_the_sync_run_in_its_worktree(
        self, refused: tuple[Outcome, str], tmp_path: Path
    ) -> None:
        assert refused[0].err.splitlines()[-1:] == [REFUSAL.format(worktree=tmp_path / SECOND)]

    def test_main_is_left_where_it_was(self, refused: tuple[Outcome, str], behind: FakeGit) -> None:
        assert behind.heads["main"] == refused[1]


class TestABranchBehindMainAfterASync:
    def test_land_exits_with_zero(self, behind: FakeGit, tmp_path: Path) -> None:
        fgraph(["sync"], tmp_path / SECOND, behind, **LANDING)
        assert fgraph(LAND_SECOND, behind.checkout, behind, **LANDING).status == 0


def test_a_branch_behind_main_by_the_record_alone_lands(tmp_path: Path) -> None:
    repo = repository(tmp_path, ENABLED)
    finish(repo, tmp_path / FIRST, "T-0001", "a.txt")
    fgraph(ADD_SECOND, repo.checkout, repo, **LANDING)
    assert fgraph(LAND_FIRST, repo.checkout, repo, **LANDING).status == 0


def test_a_branch_behind_main_lands_with_a_gate_set(tmp_path: Path) -> None:
    repo = behind_main(tmp_path, GATED)
    assert fgraph(LAND_SECOND, repo.checkout, repo, **LANDING).status == 0
