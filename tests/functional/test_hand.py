"""The criterion of S-0126: a started work item is handed to an agent where its Tasks are written.

Run end to end through `run` on the fake of the port of git, tests/functional/fake_git.py; no git
process is started (F-0047#1).
"""

from collections.abc import Sequence
from datetime import UTC, datetime
from pathlib import Path

import pytest

from tests.functional.command import Effects, Outcome, fgraph_on_fake
from tests.functional.fake_git import FakeGit

pytestmark = pytest.mark.functional

UNCHECKED: Effects = {"run_check": lambda command, directory: 0}

NOW = datetime(2026, 1, 1, tzinfo=UTC)
TITLE = "Raise the Stories fgraph lists from 0 to 1"
ADD_STORY = [
    *("add", "story", TITLE),
    *("--given", "a state", "--when", "an action", "--then", "another"),
]
ADD_TASK = [
    "add",
    "task",
    "a task title",
    "--parent",
    "S-0001",
    "--output",
    "T-0001.txt",
    "--check",
    "make test",
]
CRITERION = ("--given", "a state", "--when", "an action", "--then", "another")
ADD_FEATURE = ["add", "feature", "a feature title", "--criterion", "a criterion"]
ADD_FIRST = [*ADD_STORY[:3], *CRITERION, "--parent", "F-0001"]
ADD_SECOND = ["add", "story", "another title", *CRITERION, "--parent", "F-0001"]
TASK_OF_SECOND = [*ADD_TASK[:4], "S-0002", "--output", "T-0002.txt", *ADD_TASK[7:]]
ADD_FEATURE_STORIES = (ADD_FEATURE, ADD_FIRST, ADD_TASK, ADD_SECOND, TASK_OF_SECOND)
ADD_THIRD = ["add", "story", "a third title", *CRITERION]
TASK_OF_THIRD = [*ADD_TASK[:4], "S-0003", "--output", "T-0003.txt", *ADD_TASK[7:]]
LAND = ["land", "S-0001", "--message", "feat: land the first Story"]
LAND_THIRD = ["land", "S-0003", "--message", "feat: land the third Story"]


def fgraph(argv: Sequence[str], cwd: Path, repo: FakeGit) -> Outcome:
    """Run the command in cwd on the repository of the test, its checks unrun."""
    return fgraph_on_fake(argv, cwd, repo, **UNCHECKED)


def runs(repo: FakeGit, cwd: Path, *argvs: Sequence[str]) -> None:
    """Run each command in cwd in turn on the repository of the test."""
    for argv in argvs:
        fgraph(argv, cwd, repo)


def enable_development(project: Path) -> None:
    """Write `[development] enabled = true` as the config.toml of the record of the project."""
    record = project / ".fgraph"
    record.mkdir()
    (record / "config.toml").write_text("[development]\nenabled = true\n", encoding="utf-8")


def finish_task(repo: FakeGit, worktree: Path, task: str) -> None:
    """Start the Task in its worktree, commit a file and complete the Task at that commit."""
    fgraph(["start", task], worktree, repo)
    (worktree / f"{task}.txt").write_text("the work of the Task\n", encoding="utf-8")
    done = repo.commit_all(worktree, "feat: do the work of the Task", f"{task}.txt")
    fgraph(["complete", task, "--commit", done], worktree, repo)


def listed(repo: FakeGit, checkout: Path, item: str) -> str:
    """The line status prints for the item, from its id on."""
    out = fgraph(["status"], checkout, repo).out
    return next(line.strip() for line in out.splitlines() if line.strip().startswith(item))


def shown(repo: FakeGit, checkout: Path, *words: str) -> list[str]:
    """The lines of show S-0003 that start with one of the words after two spaces."""
    lines = fgraph(["show", "S-0003"], checkout, repo).out.splitlines()
    return [line for line in lines if line.startswith(tuple(f"  {word}" for word in words))]


@pytest.fixture
def repo(tmp_path: Path) -> FakeGit:
    """The repository of the test, its checkout of main at project."""
    return FakeGit(tmp_path / "project")


@pytest.fixture
def repository(repo: FakeGit) -> Path:
    """The checkout of main whose first commit holds the config.toml of the record.

    The config turns the development on.
    """
    enable_development(repo.checkout)
    repo.commit_all(repo.checkout, "chore: turn the development on")
    return repo.checkout


@pytest.fixture
def worktrees(tmp_path: Path) -> tuple[Path, Path]:
    """The worktrees of S-0002 and of S-0003, where their branches are checked out."""
    base = tmp_path / "project.worktrees"
    return base / "S-0002-another-title", base / "S-0003-a-third-title"


@pytest.fixture
def started(repository: Path, repo: FakeGit, tmp_path: Path) -> Path:
    """S-0001 started with no agent, S-0003 with sonnet-a1, S-0002 started by the landing of S-0001.

    S-0002 holds no agent: a landing starts it.
    """
    runs(repo, repository, *ADD_FEATURE_STORIES, ADD_THIRD, TASK_OF_THIRD)
    runs(repo, repository, ["start", "F-0001"], ["start", "S-0003", "--agent", "sonnet-a1"])
    finish_task(repo, tmp_path / "project.worktrees" / "S-0001-raise-the-stories-fgraph", "T-0001")
    fgraph(LAND, repository, repo)
    return repository


@pytest.fixture
def handed(started: Path, worktrees: tuple[Path, Path], repo: FakeGit) -> tuple[Outcome, Outcome]:
    """The hand of S-0002 from main with --dir, and the hand of S-0003 in its worktree."""
    second, third = worktrees
    record = str(second / ".fgraph")
    from_main = fgraph(["--dir", record, "hand", "S-0002", "--agent", "haiku-b1"], started, repo)
    in_worktree = fgraph(["hand", "S-0003", "--agent", "opus-b2"], third, repo)
    return from_main, in_worktree


class TestTwoStartedWorkItemsHanded:
    def test_the_hand_of_the_second_story_from_main_exits_with_zero(
        self, handed: tuple[Outcome, Outcome]
    ) -> None:
        assert handed[0].status == 0

    def test_the_hand_of_the_third_story_in_its_worktree_exits_with_zero(
        self, handed: tuple[Outcome, Outcome]
    ) -> None:
        assert handed[1].status == 0

    def test_the_hand_of_the_third_story_says_what_it_did(
        self, handed: tuple[Outcome, Outcome]
    ) -> None:
        assert handed[1].out == "handed S-0003 to opus-b2\n"

    def test_status_lists_the_new_agent_beside_the_second_story(
        self, handed: tuple[Outcome, Outcome], started: Path, repo: FakeGit
    ) -> None:
        assert listed(repo, started, "S-0002") == "S-0002  0/1 T  [haiku-b1]  another title"

    def test_status_lists_the_new_agent_beside_the_third_story(
        self, handed: tuple[Outcome, Outcome], started: Path, repo: FakeGit
    ) -> None:
        assert listed(repo, started, "S-0003") == "S-0003  0/1 T  [opus-b2]  a third title"

    def test_show_lists_the_agent_the_third_story_holds_now_alone(
        self, handed: tuple[Outcome, Outcome], started: Path, repo: FakeGit
    ) -> None:
        assert shown(repo, started, "agent") == ["  agent        opus-b2"]

    def test_the_branch_of_the_third_story_holds_the_commit_of_the_hand(
        self, handed: tuple[Outcome, Outcome], worktrees: tuple[Path, Path], repo: FakeGit
    ) -> None:
        assert repo.head(worktrees[1]).message == "fgraph: hand S-0003 to opus-b2 in the record"

    def test_the_hand_on_main_is_refused_naming_the_worktree(
        self,
        handed: tuple[Outcome, Outcome],
        started: Path,
        worktrees: tuple[Path, Path],
        repo: FakeGit,
    ) -> None:
        refused = fgraph(["hand", "S-0003", "--agent", "opus-b2"], started, repo)
        started_in = "fgraph: error: S-0003 is started: its Tasks are written in its worktree"
        expected = f"{started_in}, {worktrees[1]}"
        assert (refused.status, refused.err.splitlines()[-1]) == (2, expected)


class TestAThirdStoryHandedThenLanded:
    @pytest.fixture
    def landed(
        self,
        handed: tuple[Outcome, Outcome],
        started: Path,
        worktrees: tuple[Path, Path],
        repo: FakeGit,
    ) -> Outcome:
        finish_task(repo, worktrees[1], "T-0003")
        fgraph(["sync"], worktrees[1], repo)
        return fgraph(LAND_THIRD, started, repo)

    def test_it_is_completed_and_keeps_the_agent_it_was_handed_to(
        self, landed: Outcome, started: Path, repo: FakeGit
    ) -> None:
        assert shown(repo, started, "bucket", "agent") == [
            "  bucket       completed",
            "  agent        opus-b2",
        ]
