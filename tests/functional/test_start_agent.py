"""The criterion of S-0113: a start names the agent its work item is handed to, listed after.

Run end to end through `run` on the fake of the port of git, tests/functional/fake_git.py; no
git process is started (F-0047#1).
"""

import json
from collections.abc import Sequence
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Unpack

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
    "work.txt",
    "--check",
    "make test",
]
START = ["start", "S-0001", "--agent", "sonnet-a1"]
CRITERION = ("--given", "a state", "--when", "an action", "--then", "another")
ADD_FEATURE = ["add", "feature", "a feature title", "--criterion", "a criterion"]
ADD_FIRST = [*ADD_STORY[:3], *CRITERION, "--parent", "F-0001"]
ADD_SECOND = ["add", "story", "another title", *CRITERION, "--parent", "F-0001"]
TASK_OF_SECOND = [*ADD_TASK[:4], "S-0002", *ADD_TASK[5:]]
ADD_FEATURE_STORIES = (ADD_FEATURE, ADD_FIRST, ADD_TASK, ADD_SECOND, TASK_OF_SECOND)
LAND = ["land", "S-0001", "--message", "feat: land the first Story"]
LEAF = "S-0001-raise-the-stories-fgraph"
AGENT_LINE = "  agent        sonnet-a1\n"


def fgraph(argv: Sequence[str], cwd: Path, repo: FakeGit, **effects: Unpack[Effects]) -> Outcome:
    """Run the command in cwd on the repository of the test, given those effects."""
    return fgraph_on_fake(argv, cwd, repo, **effects)


def runs(cwd: Path, repo: FakeGit, *argvs: Sequence[str], **effects: Unpack[Effects]) -> Outcome:
    """Run each command in cwd in turn on the repository of the test; the outcome of the last."""
    outcomes = [fgraph(argv, cwd, repo, **effects) for argv in argvs]
    return outcomes[-1]


def enable_development(project: Path) -> None:
    """Write `[development] enabled = true` as the config.toml of the record of the project."""
    record = project / ".fgraph"
    record.mkdir()
    (record / "config.toml").write_text("[development]\nenabled = true\n", encoding="utf-8")


@pytest.fixture
def repo(tmp_path: Path) -> FakeGit:
    """The repository of the test, its checkout of main at tmp_path / "project"."""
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
def checkout(repository: Path, repo: FakeGit) -> Path:
    """The repository on main whose commits hold a Story in Backlog with one Task."""
    runs(repository, repo, ADD_STORY, ADD_TASK, **UNCHECKED)
    return repository


def listed(checkout: Path, repo: FakeGit) -> list[str]:
    """The lines status prints for S-0001, as printed."""
    out = fgraph(["status"], checkout, repo, **UNCHECKED).out
    return [line for line in out.splitlines() if line.startswith("  S-0001")]


def agent_of(checkout: Path, repo: FakeGit) -> Any:
    """The agent of S-0001 in the JSON of status, indexed so that its absence raises."""
    document = json.loads(fgraph(["status", "--format", "json"], checkout, repo, **UNCHECKED).out)
    found = next(i for b in document["buckets"] for i in b["items"] if i["id"] == "S-0001")
    return found["agent"]


class TestAStoryStartedWithAnAgent:
    @pytest.fixture
    def started(self, checkout: Path, repo: FakeGit) -> Outcome:
        return fgraph(START, checkout, repo, **UNCHECKED)

    def test_start_exits_with_zero(self, started: Outcome) -> None:
        assert started.status == 0

    def test_status_lists_the_agent_between_the_progress_and_the_title(
        self, started: Outcome, checkout: Path, repo: FakeGit
    ) -> None:
        assert listed(checkout, repo) == [f"  S-0001  0/1 T  [sonnet-a1]  {TITLE}"]

    def test_show_lists_the_agent(self, started: Outcome, checkout: Path, repo: FakeGit) -> None:
        assert AGENT_LINE in fgraph(["show", "S-0001"], checkout, repo, **UNCHECKED).out

    def test_the_json_of_status_holds_the_agent(
        self, started: Outcome, checkout: Path, repo: FakeGit
    ) -> None:
        assert agent_of(checkout, repo) == "sonnet-a1"


class TestAFeatureStartedWithAnAgent:
    @pytest.fixture
    def started(self, repository: Path, repo: FakeGit) -> Outcome:
        return runs(
            repository,
            repo,
            *ADD_FEATURE_STORIES,
            ["start", "F-0001", "--agent", "sonnet-a1"],
            **UNCHECKED,
        )

    def test_start_hands_its_first_work_item_to_the_agent(
        self, started: Outcome, repository: Path, repo: FakeGit
    ) -> None:
        assert AGENT_LINE in fgraph(["show", "S-0001"], repository, repo, **UNCHECKED).out


class TestTheStartALandingMakesWhileTheFirstStoryHoldsAnAgent:
    @pytest.fixture
    def landed(self, repository: Path, tmp_path: Path, repo: FakeGit) -> Outcome:
        runs(
            repository,
            repo,
            *ADD_FEATURE_STORIES,
            ["start", "F-0001", "--agent", "sonnet-a1"],
            **UNCHECKED,
        )
        worktree = tmp_path / "project.worktrees" / LEAF
        fgraph(["start", "T-0001"], worktree, repo, **UNCHECKED)
        (worktree / "work.txt").write_text("the work of the Task\n", encoding="utf-8")
        done = repo.commit_all(worktree, "feat: do the work of the Task", "work.txt")
        fgraph(
            ["complete", "T-0001", "--commit", done],
            worktree,
            repo,
            **UNCHECKED,
        )
        return fgraph(LAND, repository, repo, **UNCHECKED)

    def test_the_next_story_is_started_and_lists_no_agent(
        self, landed: Outcome, repository: Path, repo: FakeGit
    ) -> None:
        shown = fgraph(["show", "S-0002"], repository, repo, **UNCHECKED).out.splitlines()
        assert [line for line in shown if line.startswith(("  bucket", "  agent"))] == [
            "  bucket       in-progress"
        ]

    def test_the_completed_story_keeps_its_agent(
        self, landed: Outcome, repository: Path, repo: FakeGit
    ) -> None:
        assert AGENT_LINE in fgraph(["show", "S-0001"], repository, repo, **UNCHECKED).out
