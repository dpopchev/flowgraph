"""The criterion of S-0168: a start is refused for a source file a started work item names.

Run end to end through `run` on the fake of the port of git, tests/functional/fake_git.py; no
git process is started (F-0047#1).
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
CHECK = ("--check", "true")
DOCS = "changed: README.md and docs/domain-model.md"
REFUSAL = (
    "fgraph: error: S-0002 cannot start: its Tasks name src/a.py, which the Tasks of S-0001,"
    " started, name too: land S-0001 first, or name src/a.py after Read only: in a Task that"
    " does not change it"
)


def fgraph(argv: Sequence[str], cwd: Path, repo: FakeGit, **effects: Unpack[Effects]) -> Outcome:
    """Run the command in cwd on the repository of the test, given those effects."""
    return fgraph_on_fake(argv, cwd, repo, **effects)


def runs(cwd: Path, repo: FakeGit, *argvs: Sequence[str], **effects: Unpack[Effects]) -> Outcome:
    """Run each command in cwd in turn on the repository of the test; the outcome of the last."""
    outcomes = [fgraph(argv, cwd, repo, **effects) for argv in argvs]
    return outcomes[-1]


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
    story("fifth title"),
    story("sixth title"),
    task("S-0001", "changed: src/a.py, README.md and docs/domain-model.md"),
    task("S-0002", "changed: src/a.py"),
    task("S-0003", "changed: src/b.py"),
    task("S-0004", DOCS),
    task("S-0005", "changed: scripts/a.sh"),
    task("S-0006", "changed: scripts/a.sh"),
)


@pytest.fixture
def repo(tmp_path: Path) -> FakeGit:
    """The repository of the test, its checkout of main at tmp_path / "project"."""
    return FakeGit(tmp_path / "project")


@pytest.fixture
def repository(repo: FakeGit) -> Path:
    """The checkout of main, the development on, holding four Stories with one Task each."""
    path = repo.checkout
    record = path / ".fgraph"
    record.mkdir()
    (record / "config.toml").write_text("[development]\nenabled = true\n", encoding="utf-8")
    repo.commit_all(path, "chore: turn the development on")
    runs(path, repo, *RECORD, **UNCHECKED)
    return path


@pytest.fixture
def first_started(repository: Path, repo: FakeGit) -> Path:
    """The repository with S-0001 started."""
    fgraph(["start", "S-0001"], repository, repo, **UNCHECKED)
    return repository


class TestAStartOfAStoryThatNamesTheSourceFileOfAStartedStory:
    @pytest.fixture
    def refused(self, first_started: Path, repo: FakeGit) -> Outcome:
        return fgraph(["start", "S-0002"], first_started, repo, **UNCHECKED)

    def test_start_exits_with_two_and_the_one_line(self, refused: Outcome) -> None:
        assert (refused.status, refused.err.splitlines()[-1:]) == (2, [REFUSAL])

    def test_no_branch_is_made(self, refused: Outcome, repo: FakeGit) -> None:
        assert [name for name in repo.heads if name.startswith("wi/S-0002-")] == []


class TestAStartOfAStoryThatNamesAnotherSourceFile:
    def test_start_exits_with_zero(self, first_started: Path, repo: FakeGit) -> None:
        assert fgraph(["start", "S-0003"], first_started, repo, **UNCHECKED).status == 0


class TestAStartOfAStoryThatNamesTheFilesOfTheDocsOfAStartedStory:
    def test_start_exits_with_zero(self, first_started: Path, repo: FakeGit) -> None:
        assert fgraph(["start", "S-0004"], first_started, repo, **UNCHECKED).status == 0


class TestAStartOfAStoryThatNamesAFileOutsideSrcAndTestsOfAStartedStory:
    SCRIPT = (
        "fgraph: error: S-0006 cannot start: its Tasks name scripts/a.sh, which the Tasks of"
        " S-0005, started, name too: land S-0005 first, or name scripts/a.sh after Read only: in a"
        " Task that does not change it"
    )

    @pytest.fixture
    def fifth_started(self, repository: Path, repo: FakeGit) -> Path:
        fgraph(["start", "S-0005"], repository, repo, **UNCHECKED)
        return repository

    def test_start_exits_with_two_and_the_one_line(
        self, fifth_started: Path, repo: FakeGit
    ) -> None:
        refused = fgraph(["start", "S-0006"], fifth_started, repo, **UNCHECKED)
        assert (refused.status, refused.err.splitlines()[-1:]) == (2, [self.SCRIPT])

    def test_start_exits_with_zero_once_the_folder_is_shared(
        self, fifth_started: Path, repo: FakeGit
    ) -> None:
        shared = '[development]\nenabled = true\nshared_paths = "README.md, scripts/"\n'
        (fifth_started / ".fgraph" / "config.toml").write_text(shared, encoding="utf-8")
        repo.commit_all(fifth_started, "chore: share the scripts")
        assert fgraph(["start", "S-0006"], fifth_started, repo, **UNCHECKED).status == 0


class TestAStartOfAStoryOnceTheStartedStoryIsLanded:
    @pytest.fixture
    def landed(self, first_started: Path, tmp_path: Path, repo: FakeGit) -> Path:
        worktree = tmp_path / "project.worktrees" / "S-0001-first-title"
        fgraph(["start", "T-0001"], worktree, repo, **UNCHECKED)
        (worktree / "src").mkdir()
        (worktree / "src" / "a.py").write_text("A = 1\n", encoding="utf-8")
        done = repo.commit_all(worktree, "feat: do the work of the Task", "src/a.py")
        fgraph(
            ["complete", "T-0001", "--commit", done],
            worktree,
            repo,
            **UNCHECKED,
        )
        fgraph(
            ["land", "S-0001", "--message", "feat: land the first Story"],
            first_started,
            repo,
            **UNCHECKED,
        )
        return first_started

    def test_start_exits_with_zero(self, landed: Path, repo: FakeGit) -> None:
        assert fgraph(["start", "S-0002"], landed, repo, **UNCHECKED).status == 0
