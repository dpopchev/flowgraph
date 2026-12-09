"""The criterion of an ignored record: `fgraph add story` writes the Story and makes no commit.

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

UNCHECKED: Effects = {"run_check": lambda command, directory: 0}

NOW = datetime(2026, 1, 1, tzinfo=UTC)
CRITERION = ("--given", "a state", "--when", "an action", "--then", "another")
TERM = ["add", "term", "gate", "--means", "a check before a landing"]
ADD_STORY = [
    "add",
    "story",
    "Raise the Stories fgraph lists from 0 to 1",
    *CRITERION,
    "--about",
    "gate",
]
ADD_TASK = [
    "add",
    "task",
    "a task title",
    "--parent",
    "S-0001",
    "--output",
    ".gitignore",
    "--check",
    "make test",
]
STORY_FILE = Path(".fgraph") / "items" / "S-0001.toml"

# Every write of a record, from the add of a Story to its complete and the remove of another.
WRITES: tuple[Sequence[str], ...] = (
    ADD_STORY,
    ADD_TASK,
    ["add", "story", "another title", *CRITERION],
    ["amend", "S-0002", "--then", "one more"],
    ["reorder", "S-0002", "--before", "S-0001"],
    ["start", "S-0001"],
    ["start", "T-0001"],
    ["block", "T-0001", "--reason", "a reason", "--waiting-on", "someone"],
    ["unblock", "T-0001"],
    ["complete", "T-0001", "--commit", "HEAD"],
    ["complete", "S-0001", "--commit", "HEAD"],
    ["remove", "S-0002", "--reason", "a reason"],
)


def fgraph(argv: Sequence[str], cwd: Path, repo: FakeGit, **effects: Unpack[Effects]) -> Outcome:
    """Run the command in cwd on the repository of the test, given those effects."""
    return fgraph_on_fake(argv, cwd, repo, **effects)


@pytest.fixture
def repo(tmp_path: Path) -> FakeGit:
    """The repository of the test, its checkout of main at tmp_path / "project"."""
    return FakeGit(tmp_path / "project")


@pytest.fixture
def checkout(repo: FakeGit) -> Path:
    """A repository on main with one commit, whose `.gitignore` names the record.

    The config.toml of the record turns the development on, ignored as the rest of it.
    """
    path = repo.checkout
    (path / ".gitignore").write_text(".fgraph/\n", encoding="utf-8")
    repo.commit_all(path, "first")
    repo.ignore(".fgraph/")
    (path / ".fgraph").mkdir()
    (path / ".fgraph" / "config.toml").write_text(
        "[development]\nenabled = true\n", encoding="utf-8"
    )
    fgraph(TERM, path, repo, **UNCHECKED)
    return path


class TestAStoryAddedOnARecordGitIgnores:
    @pytest.fixture
    def added(self, checkout: Path, repo: FakeGit) -> Outcome:
        return fgraph(ADD_STORY, checkout, repo, **UNCHECKED)

    def test_add_exits_with_zero(self, added: Outcome) -> None:
        assert added.status == 0

    def test_add_says_the_story_is_added_and_warns_of_nothing(self, added: Outcome) -> None:
        assert (added.out, added.err) == ("added S-0001\n", "")

    def test_the_story_is_written(self, added: Outcome, checkout: Path) -> None:
        assert (checkout / STORY_FILE).is_file()

    def test_no_commit_is_made(self, added: Outcome, checkout: Path, repo: FakeGit) -> None:
        assert len(repo.subjects("main")) == 1


def write(argv: Sequence[str], checkout: Path, repo: FakeGit) -> Outcome:
    """Run the write in the checkout, its word HEAD replaced by the commit that is HEAD there."""
    head = repo.head(checkout).sha
    return fgraph([head if word == "HEAD" else word for word in argv], checkout, repo, **UNCHECKED)


def test_every_write_on_a_record_git_ignores_exits_with_zero(checkout: Path, repo: FakeGit) -> None:
    assert [write(argv, checkout, repo).status for argv in WRITES] == [0] * len(WRITES)


def test_every_write_on_a_record_git_ignores_leaves_no_commit(
    checkout: Path, repo: FakeGit
) -> None:
    for argv in WRITES:
        write(argv, checkout, repo)
    assert len(repo.subjects("main")) == 1
