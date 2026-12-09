"""The criterion of S-0115: the key development.driver is set and shown by fgraph config.

The record of a development with the key left out or set to an agent works as before: a Story
is added without a complexity and started without an agent. Run end to end through `run` on
the files of a record in a temporary directory, and on the fake of the port of git,
tests/functional/fake_git.py, for the guards; no git process is started (F-0047#1).
"""

from collections.abc import Sequence
from datetime import UTC, datetime
from pathlib import Path

import pytest

from flowgraph.cli import read_config
from tests.functional.command import Outcome, fgraph, fgraph_on_fake
from tests.functional.fake_git import FakeGit

pytestmark = pytest.mark.functional

NOW = datetime(2026, 1, 1, tzinfo=UTC)
SET_AGENT = ["config", "set", "development.driver", "agent"]
SHOW = ["config", "show"]
CONFIG = Path(".fgraph") / "config.toml"
ENABLED = "[development]\nenabled = true\n"
ADD_STORY = [
    *("add", "story", "Raise the Stories fgraph lists from 0 to 1"),
    *("--given", "a state", "--when", "an action", "--then", "another"),
]
ADD_TASK = [
    "add",
    "task",
    "a task title",
    "--parent",
    "S-0001",
    "--output",
    "an output",
    "--check",
    "make test",
]
START_PLAIN = ["start", "S-0001"]


def without_git(argv: Sequence[str], cwd: Path) -> Outcome:
    """Run the command in cwd, whose record is `.fgraph/`, on the files of that record."""
    return fgraph(argv, cwd, record=False, load_config=read_config)


def in_git(argv: Sequence[str], cwd: Path, repo: FakeGit) -> Outcome:
    """Run the command in cwd, whose record is `.fgraph/`, on its files and the fake git."""
    return fgraph_on_fake(argv, cwd, repo, record=False)


@pytest.fixture
def project(tmp_path: Path) -> Path:
    """A directory whose record holds a config.toml that turns the development on."""
    (tmp_path / ".fgraph").mkdir()
    (tmp_path / CONFIG).write_text(ENABLED, encoding="utf-8")
    return tmp_path


class TestTheDriverSetToAnAgentOnARecordWithTheDevelopmentOn:
    @pytest.fixture
    def set_agent(self, project: Path) -> Outcome:
        return without_git(SET_AGENT, project)

    def test_set_exits_with_zero(self, set_agent: Outcome) -> None:
        assert set_agent.status == 0

    def test_show_then_lists_the_driver_as_agent_in_quotes(
        self, set_agent: Outcome, project: Path
    ) -> None:
        assert 'development.driver = "agent"' in without_git(SHOW, project).out.splitlines()


class TestTheDriverLeftOutOfARecordWithTheDevelopmentOn:
    def test_show_lists_the_driver_as_developer_in_quotes(self, project: Path) -> None:
        assert 'development.driver = "developer"' in without_git(SHOW, project).out.splitlines()


@pytest.fixture
def repo(tmp_path: Path) -> FakeGit:
    """A repository on main whose first commit holds the config.toml of the record.

    The config turns the development on and leaves the driver out.
    """
    repo = FakeGit(tmp_path / "project")
    (repo.checkout / ".fgraph").mkdir()
    (repo.checkout / CONFIG).write_text(ENABLED, encoding="utf-8")
    repo.commit_all(repo.checkout, "chore: turn the development on")
    return repo


class TestAStoryAddedAndStartedOnARecordLeavingTheDriverOut:
    def test_add_without_a_complexity_exits_with_zero(self, repo: FakeGit) -> None:
        assert in_git(ADD_STORY, repo.checkout, repo).status == 0

    def test_start_without_an_agent_exits_with_zero(self, repo: FakeGit) -> None:
        in_git(ADD_STORY, repo.checkout, repo)
        in_git(ADD_TASK, repo.checkout, repo)
        assert in_git(START_PLAIN, repo.checkout, repo).status == 0
