"""The commit of a set of the configuration: `fgraph config set` is a write as any other.

It is committed alone, left uncommitted when the configuration it leaves turns the commits off,
and refused on the branch of a work item. Run end to end through `run` on the fake of the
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
SET_ENABLED = ["config", "set", "development.enabled", "true"]
SET_PARALLEL = ["config", "set", "development.parallel", "2"]
CONFIG = ".fgraph/config.toml"
ENABLED = "[development]\nenabled = true\n"
UNCOMMITTED = "[git]\ncommit = false\n"
BRANCH = "wi/S-0001-raise-the-stories-fgraph"
WORKTREE = Path("project.worktrees") / "S-0001-raise-the-stories-fgraph"


def fgraph(argv: Sequence[str], cwd: Path, repo: FakeGit, **effects: Unpack[Effects]) -> Outcome:
    """Run the command in cwd on the repository of the test, given those effects."""
    return fgraph_on_fake(argv, cwd, repo, **effects)


def log(repo: FakeGit) -> list[str]:
    """The subjects of the history of main, the last first."""
    return [message for _, message in reversed(repo.subjects("main"))]


def repository(tmp_path: Path, config: str | None) -> FakeGit:
    """A repository on main with one commit, `first`, that holds `README`.

    The commit holds that config.toml of the record too, unless there is none.
    """
    repo = FakeGit(tmp_path / "project")
    path = repo.checkout
    (path / "README").write_text("a project\n", encoding="utf-8")
    if config is not None:
        (path / ".fgraph").mkdir()
        (path / CONFIG).write_text(config, encoding="utf-8")
    repo.commit_all(path, "first")
    return repo


class TestAKeySetOnARecordWithoutAConfigFile:
    @pytest.fixture
    def repo(self, tmp_path: Path) -> FakeGit:
        repo = repository(tmp_path, None)
        fgraph(SET_ENABLED, repo.checkout, repo)
        return repo

    def test_the_set_is_committed_under_the_key(self, repo: FakeGit) -> None:
        assert log(repo) == ["chore: set development.enabled in the record", "first"]

    def test_the_commit_holds_the_config_file_alone(self, repo: FakeGit) -> None:
        assert repo.changed_files(repo.head(repo.checkout).sha) == [CONFIG]

    def test_nothing_is_left_uncommitted(self, repo: FakeGit) -> None:
        assert repo.uncommitted(repo.checkout) == []


def test_a_key_set_again_to_the_value_it_holds_makes_no_commit(tmp_path: Path) -> None:
    repo = repository(tmp_path, ENABLED)
    fgraph(SET_ENABLED, repo.checkout, repo)
    after_first = log(repo)
    outcome = fgraph(SET_ENABLED, repo.checkout, repo)
    assert (outcome, log(repo)) == (
        Outcome(0, "set development.enabled = true\n", ""),
        after_first,
    )


class TestAKeySetWithTheCommitsOff:
    @pytest.fixture
    def repo(self, tmp_path: Path) -> FakeGit:
        repo = repository(tmp_path, UNCOMMITTED)
        fgraph(["config", "set", "development.merge", "squash"], repo.checkout, repo)
        return repo

    def test_the_history_holds_no_new_commit(self, repo: FakeGit) -> None:
        assert log(repo) == ["first"]

    def test_the_config_file_is_left_changed(self, repo: FakeGit) -> None:
        assert repo.uncommitted(repo.checkout) == [CONFIG]


class TestTheCommitsTurnedOffByASet:
    @pytest.fixture
    def repo(self, tmp_path: Path) -> FakeGit:
        repo = repository(tmp_path, None)
        fgraph(["config", "set", "git.commit", "false"], repo.checkout, repo)
        return repo

    def test_the_history_holds_no_new_commit(self, repo: FakeGit) -> None:
        assert log(repo) == ["first"]

    def test_the_config_file_is_left_uncommitted(self, repo: FakeGit) -> None:
        assert repo.uncommitted(repo.checkout) == [CONFIG]


class TestTheCommitsTurnedOnByASet:
    @pytest.fixture
    def repo(self, tmp_path: Path) -> FakeGit:
        repo = repository(tmp_path, UNCOMMITTED)
        fgraph(["config", "set", "git.commit", "true"], repo.checkout, repo)
        return repo

    def test_the_set_is_committed_under_the_key(self, repo: FakeGit) -> None:
        assert log(repo) == ["chore: set git.commit in the record", "first"]

    def test_nothing_is_left_uncommitted(self, repo: FakeGit) -> None:
        assert repo.uncommitted(repo.checkout) == []


class TestAKeySetOnTheBranchOfAStartedStory:
    @pytest.fixture
    def repo(self, tmp_path: Path) -> FakeGit:
        """The repository whose Story is started, the development on."""
        repo = repository(tmp_path, ENABLED)
        for argv in (ADD_STORY, ADD_TASK, ["start", "S-0001"]):
            fgraph(argv, repo.checkout, repo)
        return repo

    @pytest.fixture
    def branch(self, repo: FakeGit) -> Path:
        """The worktree of the branch of the started Story."""
        return repo.checkout.parent / WORKTREE

    @pytest.fixture
    def refused(self, branch: Path, repo: FakeGit) -> Outcome:
        return fgraph(SET_PARALLEL, branch, repo)

    def test_set_exits_with_two_naming_the_story_the_branch_owns(self, refused: Outcome) -> None:
        assert (refused.status, refused.err.splitlines()[-1:]) == (
            2,
            [
                "fgraph: error: the configuration is not set here:"
                f" the branch {BRANCH} writes S-0001 alone"
            ],
        )

    def test_nothing_is_written_on_the_branch(
        self, refused: Outcome, branch: Path, repo: FakeGit
    ) -> None:
        assert (repo.uncommitted(branch), repo.head(branch).message) == (
            [],
            "chore: start S-0001 in the record",
        )

    def test_show_lists_the_configuration_on_the_branch(
        self, branch: Path, repo: FakeGit
    ) -> None:
        assert fgraph(["config", "show"], branch, repo).out.splitlines()[1] == (
            "development.enabled = true"
        )
