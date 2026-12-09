"""The criterion of S-0129: driven by an agent, a work item is pulled only with a complexity.

The development is on with `driver = "agent"` and no `parallel`, and the record holds S-0001 with a
Task and the complexity low and S-0002 with a Task and none, neither waiting. With the driver left
out the Tasks alone decide. Run end to end through `run` on the fake of the port of git,
tests/functional/fake_git.py; no git process is started (F-0047#1)."""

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
DRIVEN_BY_AN_AGENT = '[development]\nenabled = true\ndriver = "agent"\n'
DEVELOPMENT_ON = "[development]\nenabled = true\n"
NO_COMPLEXITY = (
    "fgraph: error: S-0002 has no complexity to start with: "
    "set it with fgraph amend S-0002 --complexity low, medium or high"
)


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
    return ["add", "story", title, *CRITERION, *held]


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


def checkout_with(config: str, repo: FakeGit) -> Path:
    """The checkout of main holding that config, S-0001 with low and S-0002 with no complexity."""
    path = repo.checkout
    (path / ".fgraph").mkdir()
    (path / ".fgraph" / "config.toml").write_text(config, encoding="utf-8")
    repo.commit_all(path, "chore: turn the development on")
    for argv in (story("title 1", "low"), story("title 2"), task("S-0001"), task("S-0002")):
        fgraph(argv, path, repo)
    return path


@pytest.fixture
def agent_checkout(repo: FakeGit) -> Path:
    """The checkout with the development driven by an agent."""
    return checkout_with(DRIVEN_BY_AN_AGENT, repo)


@pytest.fixture
def developer_checkout(repo: FakeGit) -> Path:
    """The checkout with the development on and the driver left out."""
    return checkout_with(DEVELOPMENT_ON, repo)


class TestStatusAsJsonDrivenByAnAgent:
    def test_can_start_lists_the_work_item_with_a_complexity_alone(
        self, agent_checkout: Path, repo: FakeGit
    ) -> None:
        document: dict[str, Any] = json.loads(
            fgraph(["status", "--format", "json"], agent_checkout, repo).out
        )
        assert document["can_start"] == ["S-0001"]


class TestStatusAsJsonDrivenByADeveloper:
    def test_can_start_lists_both_work_items(self, developer_checkout: Path, repo: FakeGit) -> None:
        document: dict[str, Any] = json.loads(
            fgraph(["status", "--format", "json"], developer_checkout, repo).out
        )
        assert document["can_start"] == ["S-0001", "S-0002"]


def test_a_start_with_no_complexity_is_refused_naming_it_and_the_amend(
    agent_checkout: Path,
    repo: FakeGit,
) -> None:
    refused = fgraph(["start", "S-0002"], agent_checkout, repo)
    assert (refused.status, refused.err.splitlines()[-1]) == (2, NO_COMPLEXITY)


def test_a_start_of_the_one_with_a_complexity_exits_with_zero(
    agent_checkout: Path, repo: FakeGit
) -> None:
    assert fgraph(["start", "S-0001"], agent_checkout, repo).status == 0


def test_a_start_once_amended_with_a_complexity_exits_with_zero(
    agent_checkout: Path, repo: FakeGit
) -> None:
    fgraph(["amend", "S-0002", "--complexity", "medium"], agent_checkout, repo)
    assert fgraph(["start", "S-0002"], agent_checkout, repo).status == 0


@pytest.mark.parametrize("item", ["S-0001", "S-0002"])
def test_a_start_driven_by_a_developer_exits_with_zero(
    developer_checkout: Path, item: str, repo: FakeGit
) -> None:
    assert fgraph(["start", item], developer_checkout, repo).status == 0
