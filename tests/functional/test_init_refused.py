"""The expected of B-0022: a failed `fgraph init` leaves no `.fgraph/`, and a second one makes it.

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

MAKING: Effects = {"make_dir": Path.mkdir, "remove_dir": Path.rmdir}

NOW = datetime(2026, 1, 1, tzinfo=UTC)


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
    """The repository of the test, its checkout of main at tmp_path / "project"."""
    return FakeGit(tmp_path / "project")


@pytest.fixture
def repository(repo: FakeGit) -> Path:
    """The checkout of a repository on main with one commit, holding `README` and no record."""
    (repo.checkout / "README").write_text("a project\n", encoding="utf-8")
    repo.commit_all(repo.checkout, "first")
    return repo.checkout


REFUSED = "git commit failed: refused by the hook"


class TestAnInitWhoseCommitGitRefuses:
    @pytest.fixture
    def refused(self, repository: Path, repo: FakeGit) -> Outcome:
        repo.refusing_commits = REFUSED
        return fgraph(["init"], repository, repo, record=False, **MAKING)

    def test_exits_with_two(self, refused: Outcome) -> None:
        assert refused.status == 2

    def test_prints_nothing_on_stdout(self, refused: Outcome) -> None:
        assert refused.out == ""

    def test_ends_its_error_with_the_refusal_of_git(self, refused: Outcome) -> None:
        assert refused.err.splitlines()[-1:] == [f"fgraph: error: {REFUSED}"]

    def test_makes_no_commit(self, refused: Outcome, repo: FakeGit) -> None:
        assert len(repo.subjects("main")) == 1

    def test_leaves_git_status_nothing_to_list(self, refused: Outcome, repo: FakeGit) -> None:
        assert repo.uncommitted(repo.checkout) == []

    def test_leaves_no_dot_directory_behind(self, refused: Outcome, repository: Path) -> None:
        assert not (repository / ".fgraph").exists()


class TestAnInitAfterOneGitRefused:
    @pytest.fixture
    def second(self, repository: Path, repo: FakeGit) -> Outcome:
        repo.refusing_commits = REFUSED
        fgraph(["init"], repository, repo, record=False, **MAKING)
        repo.refusing_commits = ""
        return fgraph(["init"], repository, repo, record=False, **MAKING)

    def test_exits_with_zero(self, second: Outcome) -> None:
        assert second.status == 0

    def test_prints_the_record_it_made(self, second: Outcome, repository: Path) -> None:
        last = "fgraph delivery prints what each command of the record runs\n"
        assert second.out == f"record: {repository / '.fgraph'}\n{last}"

    def test_commits_the_record_alone(self, second: Outcome, repo: FakeGit) -> None:
        head = repo.head(repo.checkout)
        assert (head.message, repo.changed_files(head.sha)) == (
            "fgraph: make the record",
            [".fgraph/config.toml"],
        )


def test_an_init_that_worked_keeps_its_config_tracked(repository: Path, repo: FakeGit) -> None:
    fgraph(["init"], repository, repo, record=False, **MAKING)
    assert [name for name in repo.head(repository).tree if name.startswith(".fgraph")] == [
        ".fgraph/config.toml"
    ]
