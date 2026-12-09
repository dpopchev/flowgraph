"""The criterion of B-0043: a write of a record git ignores by accident says so, after the write.

Run end to end through `run` on the fake of the port of git, tests/functional/fake_git.py; no git
process is started (F-0047#1). A rule
that names the record itself, and git.commit = false, stay without a warning.
"""

from collections.abc import Sequence
from datetime import UTC, datetime
from pathlib import Path
from typing import Unpack

import pytest

from tests.functional.command import Effects, Outcome, fgraph_on_fake
from tests.functional.fake_git import FakeGit

pytestmark = pytest.mark.functional

MAKING_UNCHECKED: Effects = {"run_check": lambda command, directory: 0, "make_dir": Path.mkdir}

NOW = datetime(2026, 1, 1, tzinfo=UTC)
CRITERION = ("--given", "a state", "--when", "an action", "--then", "another")
ADD_STORY = ["add", "story", "Raise the Stories fgraph lists from 0 to 1", *CRITERION]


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


def repository(repo: FakeGit, gitignore: str) -> FakeGit:
    """A repository on main whose first commit is a `.gitignore` of the given text."""
    (repo.checkout / ".gitignore").write_text(gitignore, encoding="utf-8")
    repo.commit_all(repo.checkout, "first")
    return repo


def keep_record(path: Path, config: str) -> None:
    """Make the record by hand, its config.toml of the given text."""
    (path / ".fgraph").mkdir()
    (path / ".fgraph" / "config.toml").write_text(config, encoding="utf-8")


def warning(path: Path) -> str:
    """The warning of the record of the checkout at path, ignored by the rule * of .gitignore."""
    return (
        f"fgraph: warning: nothing committed: {path / '.fgraph'}"
        " is ignored by git by the rule * of .gitignore:1\n"
    )


def untagged(item: str) -> str:
    """The warning of an add of a Story given no term: it names the amend that tags it."""
    return (
        f"fgraph: warning: {item} is about no term: tag it with fgraph amend {item} --about TERM\n"
    )


@pytest.fixture
def accidental(repo: FakeGit) -> Path:
    """A repository whose committed `.gitignore` of * and !.gitignore ignores the record."""
    repository(repo, "*\n!.gitignore\n").ignore("*")
    return repo.checkout


@pytest.fixture
def deliberate(repo: FakeGit) -> Path:
    """A repository whose `.gitignore` holds the one line `.fgraph`, naming the record."""
    repository(repo, ".fgraph\n").ignore(".fgraph")
    keep_record(repo.checkout, "[development]\nenabled = false\n")
    return repo.checkout


@pytest.fixture
def excluded(repo: FakeGit) -> Path:
    """A repository whose `.git/info/exclude` holds `/.fgraph`, naming the record."""
    repository(repo, "").ignore("/.fgraph", ".git/info/exclude")
    keep_record(repo.checkout, "[development]\nenabled = false\n")
    return repo.checkout


class TestAnInitOnARecordGitIgnoresByAccident:
    def test_init_warns_that_nothing_was_committed(self, accidental: Path, repo: FakeGit) -> None:
        init = fgraph(["init"], accidental, repo, record=False, **MAKING_UNCHECKED)
        assert (init.status, init.err) == (0, warning(accidental))


class TestAStoryAddedOnARecordGitIgnoresByAccident:
    @pytest.fixture
    def added(self, accidental: Path, repo: FakeGit) -> Outcome:
        keep_record(accidental, "[development]\nenabled = false\n")
        return fgraph(ADD_STORY, accidental, repo, record=False, **MAKING_UNCHECKED)

    def test_add_warns_that_nothing_was_committed(self, added: Outcome, accidental: Path) -> None:
        assert (added.status, added.err) == (0, warning(accidental) + untagged("S-0001"))

    def test_add_says_the_story_is_added_alone_on_the_output(self, added: Outcome) -> None:
        assert added.out == "added S-0001\n"

    def test_no_commit_is_made(self, added: Outcome, accidental: Path, repo: FakeGit) -> None:
        assert len(repo.subjects("main")) == 1


class TestAStoryAddedOnARecordTheRuleNames:
    def test_add_gives_no_nothing_committed_warning_when_the_gitignore_names_the_record(
        self, deliberate: Path, repo: FakeGit
    ) -> None:
        assert fgraph(
            ADD_STORY, deliberate, repo, record=False, **MAKING_UNCHECKED
        ).err == untagged("S-0001")

    def test_add_gives_no_nothing_committed_warning_when_the_exclude_names_the_record(
        self, excluded: Path, repo: FakeGit
    ) -> None:
        assert fgraph(ADD_STORY, excluded, repo, record=False, **MAKING_UNCHECKED).err == untagged(
            "S-0001"
        )


def test_add_gives_no_nothing_committed_warning_with_the_commits_off(
    accidental: Path, repo: FakeGit
) -> None:
    keep_record(accidental, "[git]\ncommit = false\n")
    assert fgraph(ADD_STORY, accidental, repo, record=False, **MAKING_UNCHECKED).err == untagged(
        "S-0001"
    )
