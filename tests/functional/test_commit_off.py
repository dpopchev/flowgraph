"""The criterion of the commits turned off: `fgraph add story` writes the Story, uncommitted.

The record holds a `config.toml` with `[git] commit = false`. Run end to end through `run` on the
fake of the port of git, tests/functional/fake_git.py; no git process is started (F-0047#1).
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
TERM = ["add", "term", "gate", "--means", "a check before a landing"]
ADD_STORY = [
    "add",
    "story",
    "Raise the Stories fgraph lists from 0 to 1",
    *CRITERION,
    "--about",
    "gate",
]
STORY_FILE = ".fgraph/items/S-0001.toml"


def fgraph(argv: Sequence[str], cwd: Path, repo: FakeGit, **effects: Unpack[Effects]) -> Outcome:
    """Run the command in cwd on the repository of the test, given those effects."""
    return fgraph_on_fake(argv, cwd, repo, **effects)


def log(repo: FakeGit) -> list[str]:
    """The subjects of the history of main, the last first."""
    return [message for _, message in reversed(repo.subjects("main"))]


@pytest.fixture
def repo(tmp_path: Path) -> FakeGit:
    """The repository of the test, on main with one commit holding `README` and a record.

    The record holds the config.toml that turns its commits off, and the term gate, so the add of
    the story leaves no file of the term uncommitted. The term is added outside a work tree.
    """
    repo = FakeGit(tmp_path / "project")
    path = repo.checkout
    fgraph(TERM, path, repo, open_git=lambda directory: None)
    (path / "README").write_text("a project\n", encoding="utf-8")
    (path / ".fgraph" / "config.toml").write_text("[git]\ncommit = false\n", encoding="utf-8")
    repo.commit_all(path, "first")
    return repo


@pytest.fixture
def checkout(repo: FakeGit) -> Path:
    return repo.checkout


class TestAStoryAddedWithTheCommitsOff:
    @pytest.fixture
    def added(self, checkout: Path, repo: FakeGit) -> Outcome:
        return fgraph(ADD_STORY, checkout, repo)

    def test_add_says_the_story_is_added_and_warns_of_nothing(self, added: Outcome) -> None:
        assert added == Outcome(0, "added S-0001\n", "")

    def test_the_story_is_in_the_record_and_git_log_holds_no_new_commit(
        self, added: Outcome, checkout: Path, repo: FakeGit
    ) -> None:
        shown = fgraph(["show", "S-0001"], checkout, repo).out.splitlines()[:1]
        assert (shown, log(repo)) == (
            ["S-0001  Raise the Stories fgraph lists from 0 to 1"],
            ["first"],
        )

    def test_the_file_of_the_story_is_left_uncommitted(
        self, added: Outcome, checkout: Path, repo: FakeGit
    ) -> None:
        assert repo.uncommitted(checkout) == [STORY_FILE]


def test_a_landing_with_the_commits_off_exits_with_two_and_names_both_keys(
    checkout: Path, repo: FakeGit
) -> None:
    task = ["add", "task", "a task title", "--parent", "S-0001", "--output", "an output"]
    for argv in (ADD_STORY, task, ["start", "S-0001"], ["start", "T-0001"]):
        fgraph(argv, checkout, repo)
    fgraph(["complete", "T-0001"], checkout, repo)
    refused = fgraph(["land", "S-0001", "--message", "feat: land it"], checkout, repo)
    assert (refused.status, refused.err.splitlines()[-1]) == (
        2,
        "fgraph: error: S-0001 cannot land: the development is off -- run fgraph config set"
        " git.commit true, then fgraph config set development.enabled true",
    )
