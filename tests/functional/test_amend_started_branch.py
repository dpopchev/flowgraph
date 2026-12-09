"""The amend of a started item with the development on: where the write is made, as one commit.

A started work item is amended in its worktree, one commit of its branch, and refused on main naming
that worktree; a started Feature is amended on main. Run end to end through `run` on the fake of the
port of git, tests/functional/fake_git.py; no git process is started (F-0047#1).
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
TITLE = "Raise the Stories fgraph lists from 0 to 1"
ADD_STORY = ["add", "story", TITLE, *CRITERION]
ADD_FEATURE = ["add", "feature", "a feature title", "--criterion", "a criterion"]
ADD_UNDER = [*ADD_STORY, "--parent", "F-0001"]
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
D = "the then is narrowed to one kind"
AMEND_THEN = ["amend", "S-0001", "--then", "a new state"]
AMEND_STORY = [*AMEND_THEN, "--deviation", D]
AMEND_FEATURE = ["amend", "F-0001", "--title", "another title", "--deviation", D]
NEEDED = (
    "S-0001 is started: amend it with --deviation TEXT, what changes in what it was agreed to do"
)
LEAF = "S-0001-raise-the-stories-fgraph"
WORKTREE = Path("project.worktrees") / LEAF


def fgraph(argv: Sequence[str], cwd: Path, repo: FakeGit, **effects: Unpack[Effects]) -> Outcome:
    """Run the command in cwd on the repository of the test, given those effects."""
    return fgraph_on_fake(argv, cwd, repo, **effects)


@pytest.fixture
def repo(tmp_path: Path) -> FakeGit:
    """The repository of the test, its checkout of main at tmp_path / "project"."""
    return FakeGit(tmp_path / "project")


def refusal(outcome: Outcome) -> tuple[int, list[str]]:
    """The exit status of a run and the last line of its error output."""
    return outcome.status, outcome.err.splitlines()[-1:]


def last_commit(cwd: Path, repo: FakeGit) -> tuple[str, list[str]]:
    """The subject of the last commit of cwd and the files it changed."""
    head = repo.head(cwd)
    return head.message, repo.changed_files(head.sha) or []


def started(repo: FakeGit, *argvs: Sequence[str]) -> Path:
    """The checkout of main with the development on, each command run in it in turn."""
    path = repo.checkout
    record = path / ".fgraph"
    record.mkdir()
    (record / "config.toml").write_text("[development]\nenabled = true\n", encoding="utf-8")
    repo.commit_all(path, "chore: turn the development on")
    for argv in argvs:
        fgraph(argv, path, repo)
    return path


@pytest.fixture
def checkout(tmp_path: Path, repo: FakeGit) -> Path:
    """The checkout of main: S-0001 with one Task, started on its worktree branch."""
    return started(repo, ADD_STORY, ADD_TASK, ["start", "S-0001"])


@pytest.fixture
def worktree(checkout: Path, tmp_path: Path) -> Path:
    """The worktree of the started work item."""
    return tmp_path / WORKTREE


class TestAStartedStoryAmendedInItsWorktree:
    @pytest.fixture
    def commits(self, worktree: Path, repo: FakeGit) -> int:
        return len(repo.subjects(repo.head(worktree).sha))

    @pytest.fixture
    def amended(self, commits: int, worktree: Path, repo: FakeGit) -> Outcome:
        return fgraph(AMEND_STORY, worktree, repo)

    def test_amend_exits_with_zero_and_names_the_story(self, amended: Outcome) -> None:
        assert (amended.status, amended.out) == (0, "amended S-0001\n")

    def test_the_commit_is_the_amend_with_the_file_of_the_story_alone(
        self, amended: Outcome, worktree: Path, repo: FakeGit
    ) -> None:
        assert last_commit(worktree, repo) == (
            "fgraph: amend S-0001 in the record",
            [".fgraph/items/S-0001.toml"],
        )

    def test_the_branch_holds_one_commit_more(
        self, amended: Outcome, commits: int, worktree: Path, repo: FakeGit
    ) -> None:
        assert len(repo.subjects(repo.head(worktree).sha)) == commits + 1


class TestAStartedStoryAmendedInTheCheckoutOfMain:
    @pytest.fixture
    def refused(self, checkout: Path, repo: FakeGit) -> Outcome:
        return fgraph(AMEND_STORY, checkout, repo)

    def test_amend_names_the_worktree_of_the_story(self, refused: Outcome, worktree: Path) -> None:
        where = f"its Tasks are written in its worktree, {worktree}"
        assert refusal(refused) == (2, [f"fgraph: error: S-0001 is started: {where}"])

    def test_nothing_is_written_on_main(
        self, refused: Outcome, checkout: Path, repo: FakeGit
    ) -> None:
        assert (repo.uncommitted(checkout), repo.head(checkout).message) == (
            [],
            "fgraph: start S-0001 in the record",
        )


def test_an_amend_without_a_deviation_of_a_story_on_main_is_refused(
    checkout: Path, repo: FakeGit
) -> None:
    assert refusal(fgraph(AMEND_THEN, checkout, repo)) == (2, [f"fgraph: error: {NEEDED}"])


def test_the_story_amended_in_its_worktree_is_listed_on_main_with_its_deviation(
    checkout: Path, worktree: Path, repo: FakeGit
) -> None:
    fgraph(AMEND_STORY, worktree, repo)
    shown = fgraph(["show", "S-0001"], checkout, repo).out
    assert ("  then         a new state\n" in shown, D in shown) == (True, True)


def test_the_amend_of_a_feature_on_main_is_one_commit_with_its_file_alone(repo: FakeGit) -> None:
    path = started(repo, ADD_FEATURE, ADD_UNDER, ADD_TASK, ["start", "F-0001"])
    outcome = fgraph(AMEND_FEATURE, path, repo)
    assert (outcome.status, last_commit(path, repo)) == (
        0,
        ("fgraph: amend F-0001 in the record", [".fgraph/items/F-0001.toml"]),
    )


def test_the_amend_of_a_feature_on_the_branch_of_its_work_item_is_refused(
    tmp_path: Path, repo: FakeGit
) -> None:
    started(repo, ADD_FEATURE, ADD_UNDER, ADD_TASK, ["start", "F-0001"])
    refused = fgraph(AMEND_FEATURE, tmp_path / WORKTREE, repo)
    alone = f"the branch wi/{LEAF} writes S-0001 alone"
    assert refusal(refused) == (2, [f"fgraph: error: F-0001 is not written here: {alone}"])
