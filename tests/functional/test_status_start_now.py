"""The criterion of S-0110: fgraph status lists every work item that can start now.

The record turns the development on with `parallel = 3` and holds S-0001 started, S-0002 to S-0005
in Backlog, each with a Task, S-0002 waiting for S-0004. The limit leaves two places, so S-0003 and
S-0004 can start, and S-0005 is left out by the limit, not by a dependency. Run end to end through
`run` on the fake of the port of git, tests/functional/fake_git.py; no git process is started
(F-0047#1)."""

import json
from collections.abc import Sequence
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Unpack

import pytest

from tests.functional.command import Effects, Outcome, fgraph_on_fake
from tests.functional.fake_git import FakeGit

pytestmark = pytest.mark.functional

NOW = datetime(2026, 1, 1, tzinfo=UTC)
CRITERION = ("--given", "a state", "--when", "an action", "--then", "another")
THREE_AT_ONCE = "[development]\nenabled = true\nparallel = 3\n"


def fgraph(argv: Sequence[str], cwd: Path, repo: FakeGit, **effects: Unpack[Effects]) -> Outcome:
    """Run the command in cwd on the repository of the test, given those effects."""
    return fgraph_on_fake(argv, cwd, repo, **effects)


@pytest.fixture
def repo(tmp_path: Path) -> FakeGit:
    """The repository of the test, its checkout of main at tmp_path / "project"."""
    return FakeGit(tmp_path / "project")


def story(number: int) -> list[str]:
    """The command that adds the Story of that title."""
    return ["add", "story", f"title {number}", *CRITERION]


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


RECORD = [
    *(story(number) for number in range(1, 6)),
    *(task(f"S-000{number}") for number in range(1, 6)),
    ["amend", "S-0002", "--depends-on", "S-0004"],
    ["start", "S-0001"],
]


@pytest.fixture
def checkout(repo: FakeGit) -> Path:
    """The checkout of main under parallel = 3 holding RECORD."""
    path = repo.checkout
    (path / ".fgraph").mkdir()
    (path / ".fgraph" / "config.toml").write_text(THREE_AT_ONCE, encoding="utf-8")
    repo.commit_all(path, "chore: start three work items at once")
    for argv in RECORD:
        fgraph(argv, path, repo)
    return path


class TestStatusAsText:
    @pytest.fixture
    def printed(self, checkout: Path, repo: FakeGit) -> Outcome:
        return fgraph(["status", "--backlog"], checkout, repo)

    def test_status_exits_with_zero(self, printed: Outcome) -> None:
        assert printed.status == 0

    def test_the_story_that_waits_is_marked_with_a_tilde(self, printed: Outcome) -> None:
        assert next(line for line in printed.out.splitlines() if "S-0002" in line)[0] == "~"


class TestStatusAsJson:
    @pytest.fixture
    def document(self, checkout: Path, repo: FakeGit) -> dict[str, Any]:
        return json.loads(fgraph(["status", "--format", "json"], checkout, repo).out)

    @pytest.fixture
    def exit_status(self, checkout: Path, repo: FakeGit) -> int:
        return fgraph(["status", "--format", "json"], checkout, repo).status

    def test_status_exits_with_zero(self, exit_status: int) -> None:
        assert exit_status == 0

    def test_can_start_lists_the_two_places_the_limit_leaves(
        self, document: dict[str, Any]
    ) -> None:
        assert document["can_start"] == ["S-0003", "S-0004"]

    def test_next_to_start_is_the_first_of_them(self, document: dict[str, Any]) -> None:
        assert document["next_to_start"] == "S-0003"


class TestWatchOneFrame:
    @pytest.fixture
    def watched(self, checkout: Path, repo: FakeGit) -> Outcome:
        return fgraph(["watch", "--backlog", "--count", "1"], checkout, repo)

    def test_watch_exits_with_zero(self, watched: Outcome) -> None:
        assert watched.status == 0


FEATURE = [
    ["add", "feature", "a feature title", "--criterion", "a developer sees it"],
    *(
        ["add", "story", f"title {number}", *CRITERION, "--parent", "F-0001"]
        for number in range(1, 5)
    ),
    *(task(f"S-000{number}") for number in range(1, 5)),
    ["start", "F-0001"],
]


class TestAStartedFeatureOfFourStoriesUnderParallelThree:
    @pytest.fixture
    def feature(self, repo: FakeGit) -> Path:
        path = repo.checkout
        (path / ".fgraph").mkdir()
        (path / ".fgraph" / "config.toml").write_text(THREE_AT_ONCE, encoding="utf-8")
        repo.commit_all(path, "chore: start three work items at once")
        for argv in FEATURE:
            fgraph(argv, path, repo)
        return path

    def test_can_start_lists_them(self, feature: Path, repo: FakeGit) -> None:
        document = json.loads(fgraph(["status", "--format", "json"], feature, repo).out)
        assert document["can_start"] == ["S-0002", "S-0003"]
