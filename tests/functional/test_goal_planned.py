"""The expected of B-0031: fgraph goal refuses a Feature holding a work item in Backlog not planned.

A work item with no Task, or with no complexity while the development is driven by an agent, is
refused in the words of the start of the Feature, the first such work item in start order named.
Run end to end through `run` on the fake of the port of git, tests/functional/fake_git.py; no git
process is started (F-0047#1). The red
tests were seen failing before the goal was wired; the guards pass before and after.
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
DRIVEN_BY_AN_AGENT = '[development]\nenabled = true\ndriver = "agent"\n'
DEVELOPMENT_ON = "[development]\nenabled = true\n"
FEATURE = ["add", "feature", "a feature title", "--criterion", "a developer sees it"]
NO_TASK_LINE = "fgraph: error: F-0001 cannot start: S-0001 has no Task to start with"
NO_TASK_OF_S0003 = "fgraph: error: F-0001 cannot start: S-0003 has no Task to start with"
NO_COMPLEXITY_LINE = (
    "fgraph: error: F-0001 cannot start: S-0002 has no complexity to start with: "
    "set it with fgraph amend S-0002 --complexity low, medium or high"
)
GOAL_START = "/goal Develop F-0001 until fgraph show F-0001 lists S-0001 and S-0002 completed,"


def fgraph(argv: Sequence[str], cwd: Path, repo: FakeGit, **effects: Unpack[Effects]) -> Outcome:
    """Run the command in cwd on the repository of the test, given those effects."""
    return fgraph_on_fake(argv, cwd, repo, **effects)


@pytest.fixture
def repo(tmp_path: Path) -> FakeGit:
    """The repository of the test, its checkout of main at tmp_path / "project"."""
    return FakeGit(tmp_path / "project")


def story(title: str, complexity: str | None = None) -> list[str]:
    """The command that adds the Story of that title, with that complexity when one is given."""
    held = [] if complexity is None else ["--complexity", complexity]
    return ["add", "story", title, *CRITERION, "--parent", "F-0001", *held]


def task(parent: str) -> list[str]:
    """The command that adds a Task with a check to that work item."""
    return [
        "add",
        "task",
        "a task title",
        "--parent",
        parent,
        "--output",
        "an output",
        "--check",
        "make test",
    ]


NO_TASK = [
    story("title 1", "low"),
    story("title 2", "medium"),
    story("title 3", "high"),
    task("S-0002"),
    task("S-0003"),
]
LATER_NO_TASK = [
    story("title 1", "low"),
    story("title 2", "medium"),
    story("title 3", "high"),
    task("S-0001"),
]
NO_COMPLEXITY = [
    story("title 1", "low"),
    story("title 2"),
    story("title 3"),
    task("S-0001"),
    task("S-0002"),
    task("S-0003"),
]
MIXED = [story("title 1"), story("title 2", "low"), task("S-0002")]
PLANNED = [story("title 1", "low"), story("title 2", "medium"), task("S-0001"), task("S-0002")]


def goal(path: Path, repo: FakeGit, *argv: str) -> Outcome:
    """The outcome of fgraph goal with the arguments, run in the checkout."""
    return fgraph(["goal", *argv], path, repo)


def checkout_with(config: str, commands: Sequence[Sequence[str]], repo: FakeGit) -> Path:
    """A checkout of main holding that config, F-0001 and then each command, all of them exit 0."""
    path = repo.checkout
    (path / ".fgraph").mkdir()
    (path / ".fgraph" / "config.toml").write_text(config, encoding="utf-8")
    repo.commit_all(path, "chore: turn the development on")
    for argv in [FEATURE, *commands]:
        made = fgraph(argv, path, repo)
        assert made.status == 0, f"{' '.join(argv)}: {made.err}"
    return path


@pytest.fixture
def no_task(repo: FakeGit) -> Path:
    """Driven by an agent: S-0001, the first in start order, holds no Task."""
    return checkout_with(DRIVEN_BY_AN_AGENT, NO_TASK, repo)


@pytest.fixture
def no_complexity(repo: FakeGit) -> Path:
    """Driven by an agent: S-0002 and S-0003 hold a Task and no complexity."""
    return checkout_with(DRIVEN_BY_AN_AGENT, NO_COMPLEXITY, repo)


@pytest.fixture
def mixed(repo: FakeGit) -> Path:
    """Driven by an agent: S-0001 lacks a complexity and a Task."""
    return checkout_with(DRIVEN_BY_AN_AGENT, MIXED, repo)


@pytest.fixture
def planned(repo: FakeGit) -> Path:
    """Driven by an agent: every work item in Backlog holds a Task and a complexity."""
    return checkout_with(DRIVEN_BY_AN_AGENT, PLANNED, repo)


@pytest.fixture
def later_no_task(repo: FakeGit) -> Path:
    """Driven by an agent: S-0001 holds a Task, S-0002 and S-0003 hold none, each a complexity."""
    return checkout_with(DRIVEN_BY_AN_AGENT, LATER_NO_TASK, repo)


@pytest.fixture
def developer_no_task(repo: FakeGit) -> Path:
    """Developer-driven: the driver is left out and S-0001 holds no Task."""
    return checkout_with(DEVELOPMENT_ON, NO_TASK, repo)


class TestGoalOfAPlannedFeature:
    def test_a_planned_feature_exits_with_zero(self, planned: Path, repo: FakeGit) -> None:
        assert goal(planned, repo, "F-0001").status == 0

    def test_a_planned_feature_is_worded_as_before(self, planned: Path, repo: FakeGit) -> None:
        assert goal(planned, repo, "F-0001").out.startswith(GOAL_START)

    def test_a_later_work_item_with_no_task_exits_with_zero(
        self, later_no_task: Path, repo: FakeGit
    ) -> None:
        assert goal(later_no_task, repo, "F-0001").status == 0


class TestGoalOfAFeatureNotPlanned:
    def test_no_task_exits_with_two(self, no_task: Path, repo: FakeGit) -> None:
        refused = goal(no_task, repo, "F-0001")
        assert (refused.status, refused.err.splitlines()[-1]) == (2, NO_TASK_LINE)

    def test_no_task_prints_nothing(self, no_task: Path, repo: FakeGit) -> None:
        assert goal(no_task, repo, "F-0001").out == ""

    def test_no_complexity_exits_with_two(self, no_complexity: Path, repo: FakeGit) -> None:
        refused = goal(no_complexity, repo, "F-0001")
        assert (refused.status, refused.err.splitlines()[-1]) == (2, NO_COMPLEXITY_LINE)

    def test_a_missing_task_is_named_before_a_missing_complexity(
        self, mixed: Path, repo: FakeGit
    ) -> None:
        refused = goal(mixed, repo, "F-0001")
        assert (refused.status, refused.err.splitlines()[-1]) == (2, NO_TASK_LINE)

    def test_the_first_in_the_queue_order_with_no_task_is_named(
        self, later_no_task: Path, repo: FakeGit
    ) -> None:
        fgraph(["reorder", "S-0003", "--before", "S-0001"], later_no_task, repo)
        refused = goal(later_no_task, repo, "F-0001")
        assert (refused.status, refused.err.splitlines()[-1]) == (2, NO_TASK_OF_S0003)

    def test_the_last_error_line_is_the_one_of_the_start(
        self, no_complexity: Path, repo: FakeGit
    ) -> None:
        started = fgraph(["start", "F-0001"], no_complexity, repo)
        refused = goal(no_complexity, repo, "F-0001")
        assert refused.err.splitlines()[-1:] == started.err.splitlines()[-1:]


class TestGoalRefusedBeforeThePlan:
    def test_a_driver_left_out_is_named_before_the_plan(
        self, developer_no_task: Path, repo: FakeGit
    ) -> None:
        assert "development.driver" in goal(developer_no_task, repo, "F-0001").err.splitlines()[-1]
