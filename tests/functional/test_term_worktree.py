"""The criterion of terms across worktrees: a term is written on main alone, read from a worktree.

The worktree of a started work item reads the terms of the record of main, as it reads the Task
ids of every worktree; a term added or related on its branch is refused naming the work item the
branch owns.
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
ADD_STORY = ["add", "story", "Raise the Stories fgraph lists from 0 to 1", *CRITERION]
BEFORE = ["add", "term", "gate", "--means", "a check every deliverable passes"]
AFTER = ["add", "term", "lane", "--means", "one work item in its own worktree"]
RELATE = ["relate", "gate", "part-of", "lane"]
BRANCH = "wi/S-0001-raise-the-stories-fgraph"
WORKTREE = Path("project.worktrees") / "S-0001-raise-the-stories-fgraph"


def fgraph(argv: Sequence[str], cwd: Path, repo: FakeGit, **effects: Unpack[Effects]) -> Outcome:
    """Run the command in cwd on the repository of the test, given those effects."""
    return fgraph_on_fake(argv, cwd, repo, **effects)


@pytest.fixture
def repo(tmp_path: Path) -> FakeGit:
    """The repository of the test, its checkout of main at tmp_path / "project"."""
    return FakeGit(tmp_path / "project")


@pytest.fixture
def checkout(repo: FakeGit) -> Path:
    """The checkout of main and the worktree of started S-0001, a term added before and after.

    The term added before the start is in the branch of the worktree too; the one added after it
    is on main alone.
    """
    path = repo.checkout
    (path / ".fgraph").mkdir(parents=True)
    config = path / ".fgraph" / "config.toml"
    config.write_text("[development]\nenabled = true\n", encoding="utf-8")
    repo.commit_all(path, "chore: turn the development on")
    for argv in (ADD_STORY, ADD_TASK, BEFORE, ["start", "S-0001"], AFTER):
        fgraph(argv, path, repo)
    return path


class TestTermsReadInTheWorktreeOfAStartedWorkItem:
    @pytest.fixture
    def listed(self, checkout: Path, tmp_path: Path, repo: FakeGit) -> Outcome:
        return fgraph(["terms"], tmp_path / WORKTREE, repo)

    def test_terms_exits_with_zero(self, listed: Outcome) -> None:
        assert listed.status == 0

    def test_terms_lists_those_of_main_as_main_holds_them(self, listed: Outcome) -> None:
        assert listed.out == (
            "project (1)\n  lane  one work item in its own worktree\n"
            "process (1)\n  gate  a check every deliverable passes\n"
        )

    def test_show_of_a_term_added_on_main_after_the_start_prints_its_meaning(
        self, checkout: Path, tmp_path: Path, repo: FakeGit
    ) -> None:
        shown = fgraph(["show", "lane"], tmp_path / WORKTREE, repo)
        assert "one work item in its own worktree" in shown.out


class TestATermAddedOnTheBranchOfAWorkItem:
    @pytest.fixture
    def refused(self, checkout: Path, tmp_path: Path, repo: FakeGit) -> Outcome:
        return fgraph(["add", "term", "other", "--means", "a meaning"], tmp_path / WORKTREE, repo)

    def test_exits_with_two(self, refused: Outcome) -> None:
        assert refused.status == 2

    def test_names_the_work_item_the_branch_owns(self, refused: Outcome) -> None:
        assert refused.err.endswith(
            f"fgraph: error: other is not added here: the branch {BRANCH} writes S-0001 alone\n"
        )

    def test_writes_no_file(self, refused: Outcome, tmp_path: Path) -> None:
        assert not (tmp_path / WORKTREE / ".fgraph" / "terms" / "other.toml").exists()


class TestATermRelatedOnTheBranchOfAWorkItem:
    @pytest.fixture
    def refused(self, checkout: Path, tmp_path: Path, repo: FakeGit) -> Outcome:
        return fgraph(RELATE, tmp_path / WORKTREE, repo)

    def test_exits_with_two(self, refused: Outcome) -> None:
        assert refused.status == 2

    def test_names_the_work_item_the_branch_owns_and_says_the_term_is_not_related(
        self, refused: Outcome
    ) -> None:
        assert refused.err.endswith(
            f"fgraph: error: gate is not related here: the branch {BRANCH} writes S-0001 alone\n"
        )

    def test_writes_no_relation(self, refused: Outcome, tmp_path: Path) -> None:
        gate = tmp_path / "project" / ".fgraph" / "terms" / "gate.toml"
        assert "lane" not in gate.read_text(encoding="utf-8")


class TestARelationTakenBackOnTheBranchOfAWorkItem:
    @pytest.fixture
    def refused(self, checkout: Path, tmp_path: Path, repo: FakeGit) -> Outcome:
        fgraph(RELATE, checkout, repo)
        terms = Path(".fgraph") / "terms"
        for name in ("gate", "lane"):
            (tmp_path / WORKTREE / terms / f"{name}.toml").write_text(
                (checkout / terms / f"{name}.toml").read_text(encoding="utf-8"), encoding="utf-8"
            )
        return fgraph([*RELATE, "--remove"], tmp_path / WORKTREE, repo)

    def test_exits_with_two(self, refused: Outcome) -> None:
        assert refused.status == 2

    def test_names_the_work_item_the_branch_owns(self, refused: Outcome) -> None:
        assert refused.err.endswith(
            f"fgraph: error: gate is not related here: the branch {BRANCH} writes S-0001 alone\n"
        )
