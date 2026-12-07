"""The criterion of S-0168: a start is refused for a source file a started work item names.

Run end to end through `run` on a real git repository in a temporary directory, never a faked
git; the identity of its commits comes from the environment and no git config is read.
"""

import subprocess
from datetime import UTC, datetime
from pathlib import Path

import pytest

from tests.functional.command import Effects, Outcome
from tests.functional.command import fgraph_on_git as fgraph
from tests.functional.command import runs_on_git as runs

pytestmark = pytest.mark.functional

UNCHECKED: Effects = {"run_check": lambda command, directory: 0}

NOW = datetime(2026, 1, 1, tzinfo=UTC)
CRITERION = ("--given", "a state", "--when", "an action", "--then", "another")
CHECK = ("--check", "true")
DOCS = "changed: README.md and docs/domain-model.md"
REFUSAL = (
    "fgraph: error: S-0002 cannot start: its Tasks name src/a.py, which the Tasks of S-0001,"
    " started, name too: land S-0001 first"
)
IDENTITY = {
    "GIT_AUTHOR_NAME": "a developer",
    "GIT_AUTHOR_EMAIL": "developer@example.com",
    "GIT_COMMITTER_NAME": "a developer",
    "GIT_COMMITTER_EMAIL": "developer@example.com",
}


def story(title: str) -> list[str]:
    """The arguments that add a Story of that title."""
    return ["add", "story", title, *CRITERION]


def task(parent: str, output: str) -> list[str]:
    """The arguments that add a Task of that Story whose expected output is that text."""
    return ["add", "task", "a task title", "--parent", parent, "--output", output, *CHECK]


RECORD = (
    story("first title"),
    story("second title"),
    story("third title"),
    story("fourth title"),
    task("S-0001", "changed: src/a.py, README.md and docs/domain-model.md"),
    task("S-0002", "changed: src/a.py"),
    task("S-0003", "changed: src/b.py"),
    task("S-0004", DOCS),
)


def git(cwd: Path, *args: str) -> str:
    """The output of the git command run in cwd, stripped; fails the test on a non-zero exit."""
    done = subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True, text=True)
    return done.stdout.strip()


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
def repository(tmp_path: Path) -> Path:
    """A git repository on main, the development on, holding four Stories with one Task each."""
    path = tmp_path / "project"
    path.mkdir()
    git(path, "init", "--quiet", "--initial-branch", "main")
    record = path / ".fgraph"
    record.mkdir()
    (record / "config.toml").write_text("[development]\nenabled = true\n", encoding="utf-8")
    git(path, "add", ".fgraph/config.toml")
    git(path, "commit", "--quiet", "--message", "chore: turn the development on")
    runs(path, *RECORD, **UNCHECKED)
    return path


@pytest.fixture
def first_started(repository: Path) -> Path:
    """The repository with S-0001 started."""
    fgraph(["start", "S-0001"], repository, **UNCHECKED)
    return repository


class TestAStartOfAStoryThatNamesTheSourceFileOfAStartedStory:
    @pytest.fixture
    def refused(self, first_started: Path) -> Outcome:
        return fgraph(["start", "S-0002"], first_started, **UNCHECKED)

    def test_start_exits_with_two_and_the_one_line(self, refused: Outcome) -> None:
        assert (refused.status, refused.err.splitlines()[-1:]) == (2, [REFUSAL])

    def test_no_branch_is_made(self, refused: Outcome, first_started: Path) -> None:
        assert git(first_started, "branch", "--list", "wi/S-0002-*") == ""


class TestAStartOfAStoryThatNamesAnotherSourceFile:
    def test_start_exits_with_zero(self, first_started: Path) -> None:
        assert fgraph(["start", "S-0003"], first_started, **UNCHECKED).status == 0


class TestAStartOfAStoryThatNamesTheFilesOfTheDocsOfAStartedStory:
    def test_start_exits_with_zero(self, first_started: Path) -> None:
        assert fgraph(["start", "S-0004"], first_started, **UNCHECKED).status == 0


class TestAStartOfAStoryOnceTheStartedStoryIsLanded:
    @pytest.fixture
    def landed(self, first_started: Path, tmp_path: Path) -> Path:
        worktree = tmp_path / "project.worktrees" / "S-0001-first-title"
        fgraph(["start", "T-0001"], worktree, **UNCHECKED)
        (worktree / "src").mkdir()
        (worktree / "src" / "a.py").write_text("A = 1\n", encoding="utf-8")
        git(worktree, "add", "src/a.py")
        git(worktree, "commit", "--quiet", "--message", "feat: do the work of the Task")
        fgraph(
            ["complete", "T-0001", "--commit", git(worktree, "rev-parse", "HEAD")],
            worktree,
            **UNCHECKED,
        )
        fgraph(
            ["land", "S-0001", "--message", "feat: land the first Story"],
            first_started,
            **UNCHECKED,
        )
        return first_started

    def test_start_exits_with_zero(self, landed: Path) -> None:
        assert fgraph(["start", "S-0002"], landed, **UNCHECKED).status == 0
