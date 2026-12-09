"""The criterion of S-0191: a start or a hand past `[limits]` is refused, naming the limit.

Under `limits.started` a start past as many started work items is refused, and under `limits.agent`
a start with --agent or a hand to an agent that holds as many is refused. Run end to end through
`run` on the fake of the port of git, tests/functional/fake_git.py; no git process is started
(F-0047#1).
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
TITLES = ("Raise the Stories fgraph lists from 0 to 1", "another title", "a third title")
STATE_LIMIT = "[limits]\nstarted = 1\n"
AGENT_LIMIT = "[development]\nenabled = true\n[limits]\nagent = 1\n"


def fgraph(argv: Sequence[str], cwd: Path, repo: FakeGit, **effects: Unpack[Effects]) -> Outcome:
    """Run the command in cwd on the repository of the test, given those effects."""
    return fgraph_on_fake(argv, cwd, repo, **effects)


def runs(cwd: Path, repo: FakeGit, *argvs: Sequence[str], **effects: Unpack[Effects]) -> Outcome:
    """Run each command in cwd in turn on the repository of the test; the outcome of the last."""
    outcomes = [fgraph(argv, cwd, repo, **effects) for argv in argvs]
    return outcomes[-1]


@pytest.fixture
def repo(tmp_path: Path) -> FakeGit:
    """The repository of the test, its checkout of main at tmp_path / "project"."""
    return FakeGit(tmp_path / "project")


def make_repository(repo: FakeGit, config: str, checked: bool) -> Path:
    """The checkout of main whose first commit holds the config, three Stories, a Task each.

    A Task is added with a check when the development is on, with none when it is off.
    """
    path = repo.checkout
    (path / ".fgraph").mkdir()
    (path / ".fgraph" / "config.toml").write_text(config, encoding="utf-8")
    repo.commit_all(path, "chore: set the limits")
    check = ["--check", "make test"] if checked else []
    for number, title in enumerate(TITLES, start=1):
        fgraph(["add", "story", title, *CRITERION], path, repo, **UNCHECKED)
        task = ["add", "task", "a task title", "--parent", f"S-{number:04d}"]
        fgraph([*task, "--output", f"T-{number:04d}.txt", *check], path, repo, **UNCHECKED)
    return path


@pytest.fixture
def by_state(repo: FakeGit) -> Path:
    """The checkout under limits.started = 1, the development off, with S-0001 started."""
    path = make_repository(repo, STATE_LIMIT, checked=False)
    fgraph(["start", "S-0001"], path, repo, **UNCHECKED)
    return path


@pytest.fixture
def by_agent(repo: FakeGit) -> Path:
    """The checkout under limits.agent = 1: S-0001 held by sonnet-a1, S-0002 by haiku-b1."""
    path = make_repository(repo, AGENT_LIMIT, checked=True)
    runs(path, repo, ["start", "S-0001", "--agent", "sonnet-a1"], **UNCHECKED)
    runs(path, repo, ["start", "S-0002", "--agent", "haiku-b1"], **UNCHECKED)
    return path


@pytest.fixture
def second(tmp_path: Path, by_agent: Path) -> Path:
    """The worktree of S-0002, where its branch is checked out."""
    return tmp_path / "project.worktrees" / "S-0002-another-title"


class TestAStartPastLimitsStartedOne:
    @pytest.fixture
    def refused(self, by_state: Path, repo: FakeGit) -> Outcome:
        return fgraph(["start", "S-0002"], by_state, repo, **UNCHECKED)

    def test_a_start_past_the_limit_of_the_state_exits_with_two_naming_the_limit_and_its_work_item(
        self, refused: Outcome
    ) -> None:
        expected = "fgraph: error: S-0002 cannot start: limits.started = 1, started already: S-0001"
        assert (refused.status, refused.err.splitlines()[-1:]) == (2, [expected])

    def test_nothing_is_written_by_the_start_refused(
        self, refused: Outcome, by_state: Path, repo: FakeGit
    ) -> None:
        assert (repo.uncommitted(by_state), repo.at("main").message) == (
            [],
            "fgraph: start S-0001 in the record",
        )


class TestAStartAndAHandPastLimitsAgentOne:
    def test_a_start_to_an_agent_at_its_limit_exits_with_two_naming_the_limit_and_its_work_item(
        self, by_agent: Path, repo: FakeGit
    ) -> None:
        refused = fgraph(["start", "S-0003", "--agent", "sonnet-a1"], by_agent, repo, **UNCHECKED)
        held = "S-0003 cannot be handed to sonnet-a1: limits.agent = 1, held already: S-0001"
        assert (refused.status, refused.err.splitlines()[-1:]) == (2, [f"fgraph: error: {held}"])

    def test_no_branch_is_made_by_the_start_refused(self, by_agent: Path, repo: FakeGit) -> None:
        fgraph(["start", "S-0003", "--agent", "sonnet-a1"], by_agent, repo, **UNCHECKED)
        branches = [name for name in repo.heads if name.startswith("wi/")]
        assert branches == [
            "wi/S-0001-raise-the-stories-fgraph",
            "wi/S-0002-another-title",
        ]

    def test_a_hand_to_an_agent_at_its_limit_exits_with_two_naming_the_limit_and_its_work_item(
        self, second: Path, repo: FakeGit
    ) -> None:
        refused = fgraph(["hand", "S-0002", "--agent", "sonnet-a1"], second, repo, **UNCHECKED)
        held = "S-0002 cannot be handed to sonnet-a1: limits.agent = 1, held already: S-0001"
        assert (refused.status, refused.err.splitlines()[-1:]) == (2, [f"fgraph: error: {held}"])

    def test_nothing_is_written_by_the_hand_refused(self, second: Path, repo: FakeGit) -> None:
        fgraph(["hand", "S-0002", "--agent", "sonnet-a1"], second, repo, **UNCHECKED)
        assert (repo.uncommitted(second), repo.head(second).message) == (
            [],
            "fgraph: start S-0002 in the record",
        )
