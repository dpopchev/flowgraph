"""A supersede noted in the worktree of a started work item writes the file of that item alone.

The line superseded is on main and only read; fgraph show on main lists it as superseded, read
across the worktrees. Run end to end through `run` on the fake of the port of git,
tests/functional/fake_git.py; no git process is started (F-0047#1).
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
ADD_TASK = [
    "add",
    "task",
    "a task title",
    "--parent",
    "S-0002",
    "--output",
    "an output",
    "--check",
    "make test",
]
WORKTREE = Path("project.worktrees") / "S-0002-raise-the-stories-fgraph"
SUPERSEDE = ["note", "S-0002", "--decision", "keep one file per item", "--supersedes", "S-0001#1"]
SUPERSEDED = "  decision  2026-01-01 UTC  S-0001#1  keep one store  (superseded by S-0002#1)\n"


def fgraph(argv: Sequence[str], cwd: Path, repo: FakeGit, **effects: Unpack[Effects]) -> Outcome:
    """Run the command in cwd on the repository of the test, given those effects."""
    return fgraph_on_fake(argv, cwd, repo, **effects)


@pytest.fixture
def repo(tmp_path: Path) -> FakeGit:
    """The repository of the test, its checkout of main at tmp_path / "project"."""
    return FakeGit(tmp_path / "project")


def held(checkout: Path) -> str:
    """The text of the file of S-0001 on main."""
    return (checkout / ".fgraph" / "items" / "S-0001.toml").read_text(encoding="utf-8")


@pytest.fixture
def checkout(repo: FakeGit) -> Path:
    """The checkout of main, S-0001 with a decision noted on main, and S-0002 started."""
    path = repo.checkout
    (path / ".fgraph").mkdir(parents=True)
    config = path / ".fgraph" / "config.toml"
    config.write_text("[development]\nenabled = true\n", encoding="utf-8")
    repo.commit_all(path, "chore: turn the development on")
    for argv in (
        ["add", "story", "a title that stands", *CRITERION],
        ["add", "story", "Raise the Stories fgraph lists from 0 to 1", *CRITERION],
        ADD_TASK,
        ["note", "S-0001", "--decision", "keep one store"],
        ["start", "S-0002"],
    ):
        fgraph(argv, path, repo)
    return path


class TestASupersedeNotedInTheWorktreeOfAStartedWorkItem:
    @pytest.fixture
    def before(self, checkout: Path) -> str:
        return held(checkout)

    @pytest.fixture
    def noted(self, before: str, tmp_path: Path, repo: FakeGit) -> Outcome:
        return fgraph(SUPERSEDE, tmp_path / WORKTREE, repo)

    def test_note_exits_with_zero_and_says_noted(self, noted: Outcome) -> None:
        assert (noted.status, noted.out) == (0, "noted S-0002\n")

    def test_the_worktree_commits_the_file_of_the_work_item_alone(
        self, noted: Outcome, tmp_path: Path, repo: FakeGit
    ) -> None:
        worktree = tmp_path / WORKTREE
        assert (
            repo.head(worktree).message,
            "\n".join(repo.changed_files(repo.head(worktree).sha) or []),
        ) == ("fgraph: note S-0002 in the record", ".fgraph/items/S-0002.toml")

    def test_main_is_left_clean_and_the_file_of_the_first_as_written(
        self, noted: Outcome, before: str, checkout: Path, repo: FakeGit
    ) -> None:
        assert (noted.status, "\n".join(repo.uncommitted(checkout)), held(checkout) == before) == (
            0,
            "",
            True,
        )

    def test_show_on_main_lists_the_first_as_superseded(
        self, noted: Outcome, checkout: Path, repo: FakeGit
    ) -> None:
        assert SUPERSEDED in fgraph(["show", "S-0001"], checkout, repo).out

    def test_show_in_the_worktree_lists_the_first_as_superseded(
        self, noted: Outcome, tmp_path: Path, repo: FakeGit
    ) -> None:
        assert SUPERSEDED in fgraph(["show", "S-0001"], tmp_path / WORKTREE, repo).out
