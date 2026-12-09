"""The criterion of S-0205: fgraph status names no line that a start refuses for limits.started.

The record turns the development on with `parallel = 3`, sets `limits.started` as each class says,
and holds S-0001 started with S-0002 and S-0003 in Backlog, each with a Task. Run end to end through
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
TITLES = ("title 1", "title 2", "title 3")
ONE_STARTED = "[development]\nenabled = true\nparallel = 3\n[limits]\nstarted = 1\n"
TWO_STARTED = "[development]\nenabled = true\nparallel = 3\n[limits]\nstarted = 2\n"
# With development.enabled true main never holds a started work item blocked: this one is off.
BLOCKED_ONE_STARTED = "[development]\nenabled = false\nparallel = 3\n[limits]\nstarted = 1\n"
REFUSAL = "fgraph: error: S-0002 cannot start: limits.started = 1, started already: S-0001"


def fgraph(argv: Sequence[str], cwd: Path, repo: FakeGit, **effects: Unpack[Effects]) -> Outcome:
    """Run the command in cwd on the repository of the test, given those effects."""
    return fgraph_on_fake(argv, cwd, repo, **effects)


@pytest.fixture
def repo(tmp_path: Path) -> FakeGit:
    """The repository of the test, its checkout of main at tmp_path / "project"."""
    return FakeGit(tmp_path / "project")


def arrange(argv: Sequence[str], cwd: Path, repo: FakeGit) -> None:
    """Run the command of an arrangement in cwd; raises with it and its stderr on failure."""
    done = fgraph(argv, cwd, repo)
    if done.status != 0:
        raise RuntimeError(f"fgraph {' '.join(argv)} exited {done.status}: {done.err}")


def make_checkout(path: Path, config: str, repo: FakeGit) -> Path:
    """A git repository on main under the config: S-0001 started, S-0002 and S-0003 in Backlog.

    A Task is added with a check when the development is on, with none when it is off.
    """
    (path / ".fgraph").mkdir()
    (path / ".fgraph" / "config.toml").write_text(config, encoding="utf-8")
    repo.commit_all(path, "chore: set the limits")
    check = ["--check", "make test"] if "enabled = true" in config else []
    for number, title in enumerate(TITLES, start=1):
        arrange(["add", "story", title, *CRITERION], path, repo)
        task = ["add", "task", "a task title", "--parent", f"S-{number:04d}"]
        arrange([*task, "--output", "an output", *check], path, repo)
    arrange(["start", "S-0001"], path, repo)
    return path


def can_start(path: Path, repo: FakeGit) -> list[str]:
    """The ids fgraph status --format json names as able to start."""
    document: dict[str, Any] = json.loads(fgraph(["status", "--format", "json"], path, repo).out)
    return document["can_start"]


class TestStatusWithLimitsStartedOneAndOneStarted:
    @pytest.fixture
    def checkout(self, repo: FakeGit) -> Path:
        return make_checkout(repo.checkout, ONE_STARTED, repo)

    def test_can_start_is_empty(self, checkout: Path, repo: FakeGit) -> None:
        assert can_start(checkout, repo) == []

    def test_next_to_start_is_none(self, checkout: Path, repo: FakeGit) -> None:
        document = json.loads(fgraph(["status", "--format", "json"], checkout, repo).out)
        assert document["next_to_start"] is None

    def test_the_text_counts_nothing_as_able_to_start(self, checkout: Path, repo: FakeGit) -> None:
        printed = fgraph(["status"], checkout, repo).out
        assert "can start" not in printed

    def test_start_with_no_id_exits_with_two_naming_the_limit(
        self, checkout: Path, repo: FakeGit
    ) -> None:
        refused = fgraph(["start"], checkout, repo)
        assert (refused.status, refused.err.splitlines()[-1:]) == (2, [REFUSAL])


class TestStatusWithLimitsStartedTwoAndOneStarted:
    @pytest.fixture
    def checkout(self, repo: FakeGit) -> Path:
        return make_checkout(repo.checkout, TWO_STARTED, repo)

    def test_can_start_lists_one_id(self, checkout: Path, repo: FakeGit) -> None:
        assert can_start(checkout, repo) == ["S-0002"]


class TestStatusWithALimitsStartedOneAndABlockedStart:
    @pytest.fixture
    def checkout(self, repo: FakeGit) -> Path:
        path = make_checkout(repo.checkout, BLOCKED_ONE_STARTED, repo)
        arrange(
            ["block", "S-0001", "--reason", "a reason", "--waiting-on", "developer"], path, repo
        )
        return path

    def test_can_start_lists_one_id(self, checkout: Path, repo: FakeGit) -> None:
        assert can_start(checkout, repo) == ["S-0002"]
