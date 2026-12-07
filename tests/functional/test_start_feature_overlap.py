"""The criterion of S-0207: a start of a Feature is refused for a file a started work item names.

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
ADD_FEATURE = ["add", "feature", "a feature title", "--criterion", "a criterion"]
CHECK = ("--check", "true")
IDENTITY = {
    "GIT_AUTHOR_NAME": "a developer",
    "GIT_AUTHOR_EMAIL": "developer@example.com",
    "GIT_COMMITTER_NAME": "a developer",
    "GIT_COMMITTER_EMAIL": "developer@example.com",
}


def story(title: str, parent: str | None = None) -> list[str]:
    """The arguments that add a Story of that title, under the Feature of that id when given."""
    under = [] if parent is None else ["--parent", parent]
    return ["add", "story", title, *CRITERION, *under]


def task(parent: str, output: str) -> list[str]:
    """The arguments that add a Task of that Story whose expected output is that text."""
    return ["add", "task", "a task title", "--parent", parent, "--output", output, *CHECK]


RECORD = (
    ADD_FEATURE,
    ["add", "feature", "second feature", "--criterion", "a criterion"],
    story("first title"),
    story("under first", "F-0001"),
    story("under second", "F-0002"),
    task("S-0001", "changed: src/a.py"),
    task("S-0002", "changed: src/a.py"),
    task("S-0003", "changed: README.md"),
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
    """A git repository on main, the development on, holding two Features and their Stories."""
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
    """The repository with S-0001, a Story standing alone, started."""
    fgraph(["start", "S-0001"], repository, **UNCHECKED)
    return repository


class TestAStartOfAFeatureWhoseFirstWorkItemNamesTheSourceFileOfAStartedStory:
    @pytest.fixture
    def refused(self, first_started: Path) -> Outcome:
        return fgraph(["start", "F-0001"], first_started, **UNCHECKED)

    def test_start_exits_with_two(self, refused: Outcome) -> None:
        assert refused.status == 2

    def test_last_error_line_names_the_file(self, refused: Outcome) -> None:
        assert "src/a.py" in refused.err.splitlines()[-1]

    def test_last_error_line_names_the_started_work_item(self, refused: Outcome) -> None:
        assert "S-0001" in refused.err.splitlines()[-1]

    def test_nothing_is_started(self, refused: Outcome) -> None:
        assert "started F-0001" not in refused.out


class TestAStartOfAFeatureWhoseFirstWorkItemNamesAnotherFile:
    def test_start_exits_with_zero(self, first_started: Path) -> None:
        assert fgraph(["start", "F-0002"], first_started, **UNCHECKED).status == 0
