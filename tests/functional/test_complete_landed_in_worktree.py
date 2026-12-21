"""The criterion of B-0247: the complete on main of a started Story or Bug names its landing.

Run end to end through `run` on the fake of the port of git, tests/functional/fake_git.py; no git
process is started. Refused only where the copy of main holds a Task to complete: an item merged
by hand completes on main as before.
"""

from collections.abc import Sequence
from pathlib import Path

import pytest

from tests.functional.command import Effects, Outcome, fgraph_on_fake
from tests.functional.fake_git import FakeGit

pytestmark = pytest.mark.functional

UNCHECKED: Effects = {"run_check": lambda command, directory: 0}

ADD_STORY = [
    *("add", "story", "Raise the Stories fgraph lists from 0 to 1"),
    *("--given", "a state", "--when", "an action", "--then", "another"),
]
ADD_BUG = [
    *("add", "bug", "Raise the Bugs fgraph lists from 0 to 1"),
    *("--observed", "it prints a traceback", "--expected", "it exits 2 and names the path"),
    *("--steps", "fgraph init", "--seen-on", "fgraph 0.37.0"),
]
ADD = {"S-0001": ADD_STORY, "B-0001": ADD_BUG}
SLUG = {
    "S-0001": "S-0001-raise-the-stories-fgraph",
    "B-0001": "B-0001-raise-the-bugs-fgraph",
}


def fgraph(argv: Sequence[str], cwd: Path, repo: FakeGit) -> Outcome:
    """Run the command in cwd on the repository of the test, its checks passing."""
    return fgraph_on_fake(argv, cwd, repo, **UNCHECKED)


def landed_line(item: str) -> str:
    """The line of the refusal of the complete of the item."""
    return f"{item} has its Tasks completed in its worktree: fgraph land {item} completes it"


@pytest.fixture
def repo(tmp_path: Path) -> FakeGit:
    """The repository of the test, its checkout of main at tmp_path / "project"."""
    return FakeGit(tmp_path / "project")


@pytest.fixture(params=["S-0001", "B-0001"])
def item(request: pytest.FixtureRequest) -> str:
    """The id of the Story and of the Bug, in turn."""
    return str(request.param)


@pytest.fixture
def checkout(repo: FakeGit, item: str) -> Path:
    """The checkout of main: the development on, the item with T-0001, started."""
    path = repo.checkout
    record = path / ".fgraph"
    record.mkdir()
    (record / "config.toml").write_text("[development]\nenabled = true\n", encoding="utf-8")
    repo.commit_all(path, "chore: turn the development on")
    add_task = ["add", "task", "a task", "--parent", item, "--output", "an output"]
    for argv in (ADD[item], [*add_task, "--check", "true"], ["start", item]):
        fgraph(argv, path, repo)
    return path


@pytest.fixture
def worktree(checkout: Path, tmp_path: Path, item: str) -> Path:
    """The worktree of the item."""
    return tmp_path / "project.worktrees" / SLUG[item]


class TestAnItemWhoseWorktreeCompletesItsTasksIsRefusedOnMain:
    @pytest.fixture
    def refused(self, checkout: Path, worktree: Path, repo: FakeGit, item: str) -> Outcome:
        fgraph(["start", "T-0001"], worktree, repo)
        fgraph(["complete", "T-0001", "--commit", repo.head(worktree).sha], worktree, repo)
        return fgraph(["complete", item, "--commit", repo.head(checkout).sha], checkout, repo)

    def test_the_complete_exits_with_two(self, refused: Outcome) -> None:
        assert refused.status == 2

    def test_the_refusal_names_the_landing_and_no_task(self, refused: Outcome, item: str) -> None:
        assert refused.err.endswith(f"fgraph: error: {landed_line(item)}\n")

    def test_the_item_stays_started(
        self, refused: Outcome, checkout: Path, repo: FakeGit, item: str
    ) -> None:
        assert "  bucket       in-progress\n" in fgraph(["show", item], checkout, repo).out


def test_a_task_not_completed_in_its_worktree_is_named_as_before(
    checkout: Path, worktree: Path, repo: FakeGit, item: str
) -> None:
    fgraph(["start", "T-0001"], worktree, repo)
    outcome = fgraph(["complete", item, "--commit", repo.head(checkout).sha], checkout, repo)
    assert outcome.err.endswith(f"fgraph: error: {item} has Tasks to complete first: T-0001\n")


def test_an_item_merged_by_hand_is_completed_on_main_as_before(
    checkout: Path, worktree: Path, repo: FakeGit, item: str
) -> None:
    fgraph(["start", "T-0001"], worktree, repo)
    fgraph(["complete", "T-0001", "--commit", repo.head(worktree).sha], worktree, repo)
    repo.merge_branch(checkout, f"wi/{SLUG[item]}", f"feat: land {item}")
    outcome = fgraph(["complete", item, "--commit", repo.head(checkout).sha], checkout, repo)
    assert outcome.status == 0
