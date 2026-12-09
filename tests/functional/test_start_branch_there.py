"""The start of a work item while its branch is there: refused before anything is written.

Run end to end through `run` on the fake of the port of git, tests/functional/fake_git.py; no
git process is started (F-0047#1). The start takes over no branch that is there: the developer
deletes it or gives another slug.
"""

from collections.abc import Sequence
from datetime import UTC, datetime
from pathlib import Path

import pytest

from tests.functional.command import Outcome, fgraph_on_fake
from tests.functional.fake_git import FakeGit

pytestmark = pytest.mark.functional

NOW = datetime(2026, 1, 1, tzinfo=UTC)
CRITERION = ("--given", "a state", "--when", "an action", "--then", "another")
ADD_ALONE = ["add", "story", "a title that stands alone", *CRITERION]
TASK_FOR_ALONE = [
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
ADD_FEATURE = ["add", "feature", "a feature title", "--criterion", "a criterion"]
ADD_STORY = ["add", "story", "Raise the Stories fgraph lists", *CRITERION, "--parent", "F-0001"]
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
ADDED = (ADD_ALONE, TASK_FOR_ALONE, ADD_FEATURE, ADD_STORY, ADD_TASK)
DEVELOPMENT_ON = "[development]\nenabled = true\n"
STORY_BRANCH = "wi/S-0001-a-title-that-stands"
FIRST_BRANCH = "wi/S-0002-raise-the-stories-fgraph"
LAST_ADD = "fgraph: add T-0002 of S-0002 in the record"
THERE = (
    "fgraph: error: {} cannot start: the branch {} is there already"
    " -- delete it or give another --slug"
)
BACKLOG_LINE = "  bucket       backlog"


def fgraph(argv: Sequence[str], cwd: Path, repo: FakeGit) -> Outcome:
    """Run the command in cwd on the repository of the test."""
    return fgraph_on_fake(argv, cwd, repo)


def checkout_under(path: Path, config: str) -> FakeGit:
    """A repository on main whose checkout is at the path under that config.toml, its commits
    holding ADDED.

    S-0001 stands alone and F-0001 holds S-0002, each Story in Backlog with one Task.
    """
    repo = FakeGit(path)
    record = path / ".fgraph"
    record.mkdir()
    (record / "config.toml").write_text(config, encoding="utf-8")
    repo.commit_all(path, "chore: turn the development on")
    for argv in ADDED:
        fgraph(argv, path, repo)
    return repo


def refusal(outcome: Outcome) -> tuple[int, str]:
    """The exit status of the run and the last line of its error output."""
    return (outcome.status, outcome.err.splitlines()[-1])


class TestAStoryStartedWhileItsBranchIsThere:
    @pytest.fixture
    def repo(self, tmp_path: Path) -> FakeGit:
        repo = checkout_under(tmp_path / "project", DEVELOPMENT_ON)
        repo.heads[STORY_BRANCH] = repo.at("main").sha
        return repo

    @pytest.fixture
    def refused(self, repo: FakeGit) -> Outcome:
        return fgraph(["start", "S-0001"], repo.checkout, repo)

    def test_start_exits_with_two_naming_the_branch(self, refused: Outcome) -> None:
        assert refusal(refused) == (2, THERE.format("S-0001", STORY_BRANCH))

    def test_nothing_is_written_and_no_commit_is_made(
        self, refused: Outcome, repo: FakeGit
    ) -> None:
        assert (repo.uncommitted(repo.checkout), repo.at("main").message) == ([], LAST_ADD)

    def test_the_story_stays_in_backlog(self, refused: Outcome, repo: FakeGit) -> None:
        assert fgraph(["show", "S-0001"], repo.checkout, repo).out.splitlines()[1] == BACKLOG_LINE

    def test_the_story_starts_once_the_branch_is_deleted(
        self, refused: Outcome, repo: FakeGit, tmp_path: Path
    ) -> None:
        del repo.heads[STORY_BRANCH]
        started = fgraph(["start", "S-0001"], repo.checkout, repo)
        worktree = tmp_path / "project.worktrees" / "S-0001-a-title-that-stands"
        assert (started.status, started.out) == (
            0,
            f"started S-0001\nbranch {STORY_BRANCH} in {worktree}\n",
        )

    def test_the_story_starts_under_another_slug(
        self, refused: Outcome, repo: FakeGit, tmp_path: Path
    ) -> None:
        started = fgraph(["start", "S-0001", "--slug", "another"], repo.checkout, repo)
        worktree = tmp_path / "project.worktrees" / "S-0001-another"
        assert (started.status, started.out) == (
            0,
            f"started S-0001\nbranch wi/S-0001-another in {worktree}\n",
        )


def test_a_story_started_under_a_slug_whose_branch_is_there_is_refused_naming_it(
    tmp_path: Path,
) -> None:
    repo = checkout_under(tmp_path / "project", DEVELOPMENT_ON)
    repo.heads["wi/S-0001-a-slug"] = repo.at("main").sha
    refused = fgraph(["start", "S-0001", "--slug", "a-slug"], repo.checkout, repo)
    assert refusal(refused) == (2, THERE.format("S-0001", "wi/S-0001-a-slug"))


def test_a_story_started_twice_is_refused_in_its_own_words(tmp_path: Path) -> None:
    repo = checkout_under(tmp_path / "project", DEVELOPMENT_ON)
    fgraph(["start", "S-0001"], repo.checkout, repo)
    again = fgraph(["start", "S-0001"], repo.checkout, repo)
    assert refusal(again) == (2, "fgraph: error: S-0001 is started already")


class TestAFeatureStartedWhileTheBranchItWouldMakeIsThere:
    @pytest.fixture
    def repo(self, tmp_path: Path) -> FakeGit:
        repo = checkout_under(tmp_path / "project", DEVELOPMENT_ON)
        repo.heads[FIRST_BRANCH] = repo.at("main").sha
        return repo

    @pytest.fixture
    def refused(self, repo: FakeGit) -> Outcome:
        return fgraph(["start", "F-0001"], repo.checkout, repo)

    def test_start_exits_with_two_naming_the_branch(self, refused: Outcome) -> None:
        assert refusal(refused) == (2, THERE.format("F-0001", FIRST_BRANCH))

    def test_nothing_is_written_and_no_commit_is_made(
        self, refused: Outcome, repo: FakeGit
    ) -> None:
        assert (repo.uncommitted(repo.checkout), repo.at("main").message) == ([], LAST_ADD)

    def test_the_feature_stays_in_backlog(self, refused: Outcome, repo: FakeGit) -> None:
        assert fgraph(["show", "F-0001"], repo.checkout, repo).out.splitlines()[1] == BACKLOG_LINE

    def test_the_feature_starts_once_the_branch_is_deleted(
        self, refused: Outcome, repo: FakeGit, tmp_path: Path
    ) -> None:
        del repo.heads[FIRST_BRANCH]
        started = fgraph(["start", "F-0001"], repo.checkout, repo)
        worktree = tmp_path / "project.worktrees" / "S-0002-raise-the-stories-fgraph"
        assert (started.status, started.out) == (
            0,
            f"started F-0001 with S-0002\nbranch {FIRST_BRANCH} in {worktree}\n",
        )


def test_a_feature_started_under_a_slug_whose_branch_is_there_is_refused_naming_it(
    tmp_path: Path,
) -> None:
    repo = checkout_under(tmp_path / "project", DEVELOPMENT_ON)
    repo.heads["wi/S-0002-a-slug"] = repo.at("main").sha
    refused = fgraph(["start", "F-0001", "--slug", "a-slug"], repo.checkout, repo)
    assert refusal(refused) == (2, THERE.format("F-0001", "wi/S-0002-a-slug"))
