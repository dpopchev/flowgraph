"""The criterion of B-0043: a write of a record git ignores by accident says so, after the write.

Run end to end through `run` on a real git repository in a temporary directory, never a faked
git; the identity of its commits comes from the environment and no git config is read. A rule
that names the record itself, and git.commit = false, stay without a warning.
"""

import subprocess
from datetime import UTC, datetime
from pathlib import Path

import pytest

from tests.functional.command import Effects, Outcome
from tests.functional.command import fgraph_on_git as fgraph

pytestmark = pytest.mark.functional

MAKING_UNCHECKED: Effects = {"run_check": lambda command, directory: 0, "make_dir": Path.mkdir}

NOW = datetime(2026, 1, 1, tzinfo=UTC)
CRITERION = ("--given", "a state", "--when", "an action", "--then", "another")
ADD_STORY = ["add", "story", "Raise the Stories fgraph lists from 0 to 1", *CRITERION]
IDENTITY = {
    "GIT_AUTHOR_NAME": "a developer",
    "GIT_AUTHOR_EMAIL": "developer@example.com",
    "GIT_COMMITTER_NAME": "a developer",
    "GIT_COMMITTER_EMAIL": "developer@example.com",
}


def git(cwd: Path, *args: str) -> str:
    """The output of the git command run in cwd, stripped; fails the test on a non-zero exit."""
    done = subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True, text=True)
    return done.stdout.strip()


def repository(tmp_path: Path, gitignore: str) -> Path:
    """A git repository on main whose first commit is a `.gitignore` of the given text."""
    path = tmp_path / "project"
    path.mkdir()
    git(path, "init", "--quiet", "--initial-branch", "main")
    (path / ".gitignore").write_text(gitignore, encoding="utf-8")
    git(path, "add", "--force", ".gitignore")
    git(path, "commit", "--quiet", "--message", "first")
    return path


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


@pytest.fixture(autouse=True)
def environment(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """The identity of every commit from the environment, and no git config of the machine."""
    for name, value in IDENTITY.items():
        monkeypatch.setenv(name, value)
    empty = tmp_path / "gitconfig"
    empty.touch()
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", str(empty))
    monkeypatch.setenv("GIT_CONFIG_NOSYSTEM", "1")


@pytest.fixture
def accidental(tmp_path: Path) -> Path:
    """A repository whose committed `.gitignore` of * and !.gitignore ignores the record."""
    return repository(tmp_path, "*\n!.gitignore\n")


@pytest.fixture
def deliberate(tmp_path: Path) -> Path:
    """A repository whose `.gitignore` holds the one line `.fgraph`, naming the record."""
    path = repository(tmp_path, ".fgraph\n")
    keep_record(path, "[development]\nenabled = false\n")
    return path


@pytest.fixture
def excluded(tmp_path: Path) -> Path:
    """A repository whose `.git/info/exclude` holds `/.fgraph`, naming the record."""
    path = repository(tmp_path, "")
    (path / ".git" / "info").mkdir(exist_ok=True)
    (path / ".git" / "info" / "exclude").write_text("/.fgraph\n", encoding="utf-8")
    keep_record(path, "[development]\nenabled = false\n")
    return path


class TestAnInitOnARecordGitIgnoresByAccident:
    def test_init_warns_that_nothing_was_committed(self, accidental: Path) -> None:
        init = fgraph(["init"], accidental, record=False, **MAKING_UNCHECKED)
        assert (init.status, init.err) == (0, warning(accidental))


class TestAStoryAddedOnARecordGitIgnoresByAccident:
    @pytest.fixture
    def added(self, accidental: Path) -> Outcome:
        keep_record(accidental, "[development]\nenabled = false\n")
        return fgraph(ADD_STORY, accidental, record=False, **MAKING_UNCHECKED)

    def test_add_warns_that_nothing_was_committed(self, added: Outcome, accidental: Path) -> None:
        assert (added.status, added.err) == (0, warning(accidental) + untagged("S-0001"))

    def test_add_says_the_story_is_added_alone_on_the_output(self, added: Outcome) -> None:
        assert added.out == "added S-0001\n"

    def test_no_commit_is_made(self, added: Outcome, accidental: Path) -> None:
        assert git(accidental, "rev-list", "--count", "HEAD") == "1"


class TestAStoryAddedOnARecordTheRuleNames:
    def test_add_gives_no_nothing_committed_warning_when_the_gitignore_names_the_record(
        self, deliberate: Path
    ) -> None:
        assert fgraph(ADD_STORY, deliberate, record=False, **MAKING_UNCHECKED).err == untagged(
            "S-0001"
        )

    def test_add_gives_no_nothing_committed_warning_when_the_exclude_names_the_record(
        self, excluded: Path
    ) -> None:
        assert fgraph(ADD_STORY, excluded, record=False, **MAKING_UNCHECKED).err == untagged(
            "S-0001"
        )


def test_add_gives_no_nothing_committed_warning_with_the_commits_off(accidental: Path) -> None:
    keep_record(accidental, "[git]\ncommit = false\n")
    assert fgraph(ADD_STORY, accidental, record=False, **MAKING_UNCHECKED).err == untagged("S-0001")
