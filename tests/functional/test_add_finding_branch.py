"""A finding filed from the branch of a started Story: refused, and the refusal names the hand-back.

Run end to end through `run` on the fake of the port of git, tests/functional/fake_git.py; no git
process is started (F-0047#1).
"""

from collections.abc import Sequence
from datetime import UTC, datetime
from pathlib import Path
from typing import Unpack

import pytest

from tests.functional.command import Effects, Outcome, fgraph_on_fake
from tests.functional.fake_git import FakeGit

pytestmark = pytest.mark.functional


NOW = datetime(2026, 1, 1, tzinfo=UTC)
CRITERION = ("--given", "a state", "--when", "an action", "--then", "another")
ADD_STORY = ["add", "story", "Raise the Stories fgraph lists from 0 to 1", *CRITERION]
ADD_TASK = [
    "add",
    "task",
    "a task title",
    "--parent",
    "S-0001",
    "--output",
    "an output",
    "--check",
    "make test",
]
ADD_FINDING = [
    "add",
    "bug",
    "a finding title",
    "--observed",
    "something happens",
    "--expected",
    "something else happens",
    "--steps",
    "fgraph init",
    "--seen-on",
    "fgraph 0.37.0",
    "--filed-during",
    "S-0001",
]
BRANCH = "wi/S-0001-raise-the-stories-fgraph"
WORKTREE = Path("project.worktrees") / "S-0001-raise-the-stories-fgraph"
ALONE = f"the branch {BRANCH} writes S-0001 alone"
HAND_BACK = (
    "put the finding in your hand-back and the coordinator files it on main "
    "with fgraph add --filed-during S-0001"
)


def fgraph(argv: Sequence[str], cwd: Path, repo: FakeGit, **effects: Unpack[Effects]) -> Outcome:
    """Run the command in cwd on the repository of the test, given those effects."""
    return fgraph_on_fake(argv, cwd, repo, **effects)


@pytest.fixture
def repo(tmp_path: Path) -> FakeGit:
    """The repository of the test, its checkout of main at tmp_path / "project"."""
    return FakeGit(tmp_path / "project")


def turn_development_on(repo: FakeGit) -> None:
    """Commit `[development] enabled = true` as the config.toml of the record of the checkout."""
    record = repo.checkout / ".fgraph"
    record.mkdir()
    (record / "config.toml").write_text("[development]\nenabled = true\n", encoding="utf-8")
    repo.commit_all(repo.checkout, "chore: turn the development on")


@pytest.fixture
def checkout(repo: FakeGit) -> Path:
    """The checkout of main: S-0001 started on its worktree branch."""
    path = repo.checkout
    turn_development_on(repo)
    for argv in (ADD_STORY, ADD_TASK, ["start", "S-0001"]):
        fgraph(argv, path, repo)
    return path


@pytest.fixture
def branch(checkout: Path, tmp_path: Path) -> Path:
    """The worktree of the branch of the started Story."""
    return tmp_path / WORKTREE


@pytest.fixture
def refused(branch: Path, repo: FakeGit) -> Outcome:
    return fgraph(ADD_FINDING, branch, repo)


def test_add_finding_exits_with_two(refused: Outcome) -> None:
    assert refused.status == 2


def test_add_finding_names_the_hand_back(refused: Outcome) -> None:
    assert refused.err.splitlines()[-1:] == [
        f"fgraph: error: B-0001 is not written here: {ALONE}; {HAND_BACK}"
    ]


def test_nothing_is_written_on_the_branch(refused: Outcome, branch: Path, repo: FakeGit) -> None:
    assert ("\n".join(repo.uncommitted(branch)), repo.head(branch).message) == (
        "",
        "fgraph: start S-0001 in the record",
    )
