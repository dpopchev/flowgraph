"""The criterion of a term written on main: one write, one commit, which holds the term alone.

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
ADD_TERM = ["add", "term", "gate", "--means", "a check every deliverable passes"]


def fgraph(argv: Sequence[str], cwd: Path, repo: FakeGit, **effects: Unpack[Effects]) -> Outcome:
    """Run the command in cwd on the repository of the test, given those effects."""
    return fgraph_on_fake(argv, cwd, repo, **effects)


@pytest.fixture
def repo(tmp_path: Path) -> FakeGit:
    """The repository of the test, its checkout of main at tmp_path / "project"."""
    return FakeGit(tmp_path / "project")


@pytest.fixture
def checkout(repo: FakeGit) -> Path:
    """The checkout of main with one commit, whose record is tracked."""
    path = repo.checkout
    (path / ".fgraph").mkdir(parents=True)
    (path / ".fgraph" / "config.toml").write_text("[git]\ncommit = true\n", encoding="utf-8")
    repo.commit_all(path, "first")
    return path


class TestATermAddedOnMain:
    @pytest.fixture
    def added(self, checkout: Path, repo: FakeGit) -> Outcome:
        return fgraph(ADD_TERM, checkout, repo)

    def test_add_exits_with_zero(self, added: Outcome) -> None:
        assert added.status == 0

    def test_add_says_the_term_is_added(self, added: Outcome) -> None:
        assert added.out == "added gate\n"

    def test_the_write_is_one_commit_on_main(
        self, added: Outcome, checkout: Path, repo: FakeGit
    ) -> None:
        assert len(repo.subjects("main")) == 2

    def test_the_commit_says_what_was_added(
        self, added: Outcome, checkout: Path, repo: FakeGit
    ) -> None:
        assert repo.head(checkout).message == "fgraph: add term gate in the record"

    def test_the_commit_holds_only_the_file_of_the_term(
        self, added: Outcome, checkout: Path, repo: FakeGit
    ) -> None:
        assert (
            "\n".join(repo.changed_files(repo.head(checkout).sha) or [])
            == ".fgraph/terms/gate.toml"
        )


class TestATermAddedAgain:
    @pytest.fixture
    def again(self, checkout: Path, repo: FakeGit) -> Outcome:
        fgraph(ADD_TERM, checkout, repo)
        return fgraph([*ADD_TERM[:-1], "another meaning"], checkout, repo)

    def test_exits_with_two(self, again: Outcome) -> None:
        assert again.status == 2

    def test_names_the_term_the_record_holds_already(self, again: Outcome) -> None:
        assert again.err.endswith("fgraph: error: the record holds the term 'gate' already\n")

    def test_makes_no_commit(self, again: Outcome, checkout: Path, repo: FakeGit) -> None:
        assert len(repo.subjects("main")) == 2


class TestTwoTermsRelatedOnMain:
    @pytest.fixture
    def related(self, checkout: Path, repo: FakeGit) -> Outcome:
        fgraph(ADD_TERM, checkout, repo)
        fgraph(
            ["add", "term", "lane", "--means", "one work item in its own worktree"], checkout, repo
        )
        return fgraph(["relate", "gate", "part-of", "lane"], checkout, repo)

    def test_the_write_is_one_commit_on_main(
        self, related: Outcome, checkout: Path, repo: FakeGit
    ) -> None:
        assert len(repo.subjects("main")) == 4

    def test_the_commit_says_what_was_related(
        self, related: Outcome, checkout: Path, repo: FakeGit
    ) -> None:
        assert repo.head(checkout).message == "fgraph: relate gate in the record"

    def test_the_commit_holds_only_the_file_of_the_first_term(
        self, related: Outcome, checkout: Path, repo: FakeGit
    ) -> None:
        assert (
            "\n".join(repo.changed_files(repo.head(checkout).sha) or [])
            == ".fgraph/terms/gate.toml"
        )
