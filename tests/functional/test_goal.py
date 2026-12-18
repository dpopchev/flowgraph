"""The criterion of S-0117: one command prints the /goal line of a Feature for a developer to paste.

Run end to end through `run` on the fake of the port of git, tests/functional/fake_git.py; no git
process is started (F-0047#1).
"""

from collections.abc import Sequence
from datetime import UTC, datetime
from pathlib import Path
from typing import Unpack

import pytest

from flowgraph.record import read_config
from tests.functional.command import Effects, Outcome, fgraph_on_fake
from tests.functional.fake_git import FakeGit

pytestmark = pytest.mark.functional

NOW = datetime(2026, 1, 1, tzinfo=UTC)
CRITERION = ("--given", "a state", "--when", "an action", "--then", "another")
RECORD = [
    ["add", "feature", "the first feature", "--criterion", "a criterion"],
    ["add", "story", "the first story", *CRITERION, "--parent", "F-0001", "--complexity", "low"],
    ["add", "story", "the second story", *CRITERION, "--parent", "F-0001", "--complexity", "low"],
    ["add", "story", "the third story", *CRITERION, "--parent", "F-0001", "--complexity", "low"],
    ["add", "feature", "the second feature", "--criterion", "a criterion"],
    ["add", "task", "a task title", "--parent", "S-0001", "--output", "an output"],
    ["add", "task", "a task title", "--parent", "S-0002", "--output", "an output"],
    ["add", "task", "a task title", "--parent", "S-0003", "--output", "an output"],
]
ENABLED = ["config", "set", "development.enabled", "true"]
PARALLEL = ["config", "set", "development.parallel", "3"]
DRIVER = ["config", "set", "development.driver", "agent"]
LINE = (
    "/goal Develop F-0001 until fgraph show F-0001 lists S-0001, S-0002 and S-0003 completed, "
    "or stop after 8 hours. This session is the coordinator: it hands each whole work item to "
    "one subagent, at most 3 at once as development.parallel says. The goal is met as well when "
    "this session prints [HALT] <id>: <the decision needed> on a change to a criterion, a Task "
    "or the scope of a work item, or a removal, that the developer has not agreed.\n"
)


def fgraph(argv: Sequence[str], cwd: Path, repo: FakeGit, **effects: Unpack[Effects]) -> Outcome:
    """Run the command in cwd on the repository of the test, given those effects."""
    return fgraph_on_fake(argv, cwd, repo, **effects)


def checkout(base: Path, name: str, *settings: list[str]) -> FakeGit:
    """A repository on main: F-0001 with three planned Stories, an empty F-0002."""
    repo = FakeGit(base / name)
    repo.commit_all(repo.checkout, "chore: start the project")
    for argv in [*RECORD, *settings]:
        made = fgraph(argv, repo.checkout, repo)
        assert made.status == 0, f"{' '.join(argv)}: {made.err}"
    return repo


@pytest.fixture(scope="module")
def environment(tmp_path_factory: pytest.TempPathFactory) -> Path:
    """A directory to make the repositories in."""
    return tmp_path_factory.mktemp("goal").resolve()


@pytest.fixture(scope="module")
def driven_by_agent(environment: Path) -> FakeGit:
    """A record with the development on, development.parallel 3 and the driver an agent."""
    return checkout(environment, "agent", ENABLED, PARALLEL, DRIVER)


@pytest.fixture(scope="module")
def driven_by_developer(environment: Path) -> FakeGit:
    """A record with the development on and the driver left out, so a developer drives."""
    return checkout(environment, "developer", ENABLED, PARALLEL)


@pytest.fixture(scope="module")
def development_off(environment: Path) -> FakeGit:
    """A record with the development off."""
    return checkout(environment, "off")


def goal(repo: FakeGit, *argv: str) -> Outcome:
    """The outcome of fgraph goal with the arguments, run in the checkout."""
    return fgraph(["goal", *argv], repo.checkout, repo)


class TestTheGoalOfAFeature:
    @pytest.fixture
    def printed(self, driven_by_agent: FakeGit) -> Outcome:
        return goal(driven_by_agent, "F-0001")

    def test_it_exits_with_zero(self, printed: Outcome) -> None:
        assert printed.status == 0

    def test_it_prints_exactly_one_newline(self, printed: Outcome) -> None:
        assert printed.out.count("\n") == 1

    def test_it_ends_the_line_with_that_newline(self, printed: Outcome) -> None:
        assert printed.out.endswith("\n")

    def test_it_prints_the_line_with_the_bound_of_8_hours(self, printed: Outcome) -> None:
        assert printed.out == LINE

    def test_the_line_is_under_4000_characters(self, printed: Outcome) -> None:
        assert 0 < len(printed.out) < 4000

    def test_it_bounds_the_goal_by_the_hours_asked(self, driven_by_agent: FakeGit) -> None:
        assert goal(driven_by_agent, "F-0001", "--hours", "4").out == LINE.replace("8", "4", 1)


def read_goal(repo: FakeGit) -> Outcome:
    """The outcome of fgraph goal for F-0001, the configuration read as the file writes it."""
    return fgraph(["goal", "F-0001"], repo.checkout, repo, load_config=read_config)


@pytest.fixture(scope="module")
def by_default(environment: Path) -> FakeGit:
    """The development on, an agent driving, neither limit set."""
    return checkout(environment, "by-default", ENABLED, DRIVER)


@pytest.fixture(scope="module")
def set_to_two(environment: Path) -> FakeGit:
    """As by_default with limits.started 2 and development.parallel 3."""
    started = ["config", "set", "limits.started", "2"]
    return checkout(environment, "two", ENABLED, DRIVER, PARALLEL, started)


class TestTheGoalNamesTheKeyOfTheLimit:
    def test_limits_started_left_out_is_named_as_three_at_once(self, by_default: FakeGit) -> None:
        assert "at most 3 at once as limits.started says." in read_goal(by_default).out

    def test_the_smaller_of_parallel_and_limits_started_is_named_with_its_key(
        self, set_to_two: FakeGit
    ) -> None:
        assert "at most 2 at once as limits.started says." in read_goal(set_to_two).out

    def test_parallel_alone_is_named_as_before_with_limits_started_left_out(
        self, driven_by_agent: FakeGit
    ) -> None:
        assert read_goal(driven_by_agent).out == LINE


class TestTheGoalRefused:
    def test_a_driver_left_out_is_refused_naming_development_driver(
        self, driven_by_developer: FakeGit
    ) -> None:
        assert "development.driver" in goal(driven_by_developer, "F-0001").err

    def test_a_development_off_is_refused_naming_development_enabled(
        self, development_off: FakeGit
    ) -> None:
        assert "development.enabled" in goal(development_off, "F-0001").err

    def test_a_feature_with_no_work_item_is_refused_saying_it_holds_none_in_backlog(
        self, driven_by_agent: FakeGit
    ) -> None:
        assert "F-0002 holds no work item in Backlog" in goal(driven_by_agent, "F-0002").err

    def test_hours_of_0_are_refused_saying_a_whole_number_of_1_or_more(
        self, driven_by_agent: FakeGit
    ) -> None:
        assert "a whole number of 1 or more" in goal(driven_by_agent, "F-0001", "--hours", "0").err
