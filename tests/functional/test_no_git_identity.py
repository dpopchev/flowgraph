"""The expected of B-0038: no git identity gives one line of fgraph and writes nothing.

Run end to end through `run` on the fake of the port of git, tests/functional/fake_git.py, which
refuses a commit with the GitError of no identity; no git process is started (F-0047#1). That
git itself refuses a commit with no identity is proved by tests/development/git/test_git_command.py.
"""

from collections.abc import Sequence
from datetime import UTC, datetime
from pathlib import Path
from typing import Unpack

import pytest

from flowgraph.development.git_command import NO_IDENTITY
from tests.functional.command import Effects, Outcome, fgraph_on_fake
from tests.functional.fake_git import FakeGit

pytestmark = pytest.mark.functional

MAKING: Effects = {"make_dir": Path.mkdir, "remove_dir": Path.rmdir}

NOW = datetime(2026, 1, 1, tzinfo=UTC)
LINE = f"fgraph: error: {NO_IDENTITY}"


def fgraph(
    argv: Sequence[str],
    cwd: Path,
    repo: FakeGit,
    *,
    record: bool = True,
    **effects: Unpack[Effects],
) -> Outcome:
    """Run the command in cwd on the repository of the test, given those effects."""
    return fgraph_on_fake(argv, cwd, repo, record=record, **effects)


@pytest.fixture
def repo(tmp_path: Path) -> FakeGit:
    """A repository on main with no commit, whose commits are refused for want of an identity."""
    repo = FakeGit(tmp_path / "project")
    repo.refusing_commits = NO_IDENTITY
    return repo


@pytest.fixture
def checkout(repo: FakeGit) -> Path:
    """The checkout of the repository."""
    return repo.checkout


class TestAnInitWithoutIdentity:
    @pytest.fixture
    def refused(self, checkout: Path, repo: FakeGit) -> Outcome:
        return fgraph(["init"], checkout, repo, record=False, **MAKING)

    def test_exits_with_two(self, refused: Outcome) -> None:
        assert refused.status == 2

    def test_leaves_no_dot_directory_behind(self, refused: Outcome, checkout: Path) -> None:
        assert not (checkout / ".fgraph").exists()

    def test_ends_its_error_with_the_one_line_of_fgraph(self, refused: Outcome) -> None:
        assert refused.err.splitlines()[1:] == [LINE]


class TestAnAddWithoutIdentity:
    @pytest.fixture
    def refused(self, checkout: Path, repo: FakeGit) -> Outcome:
        (checkout / ".fgraph").mkdir()
        return fgraph(
            [
                "add",
                "story",
                "a title",
                "--given",
                "a state",
                "--when",
                "an action",
                "--then",
                "another",
            ],
            checkout,
            repo,
            record=False,
            **MAKING,
        )

    def test_exits_with_two(self, refused: Outcome) -> None:
        assert refused.status == 2

    def test_leaves_no_item_behind(self, refused: Outcome, checkout: Path) -> None:
        assert not (checkout / ".fgraph" / "items" / "S-0001.toml").exists()

    def test_ends_its_error_with_the_one_line_of_fgraph(self, refused: Outcome) -> None:
        assert refused.err.splitlines()[1:] == [LINE]
