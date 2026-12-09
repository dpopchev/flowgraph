"""The criterion of S-0127: an item of the Backlog is marked and started only once planned.

The development is on with no `parallel`, and the record holds S-0001 alone with no Task, S-0002
alone with a Task, F-0001 with no work item, F-0002 with S-0003 planned and S-0004 without a Task,
and F-0003 with S-0005 and S-0006 each planned. Run end to end through `run` on the fake of the
port of git, tests/functional/fake_git.py; no git process is started (F-0047#1).
"""

import json
from collections.abc import Sequence
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import pytest

from tests.functional.command import Outcome, fgraph_on_fake
from tests.functional.fake_git import FakeGit

pytestmark = pytest.mark.functional

NOW = datetime(2026, 1, 1, tzinfo=UTC)
CRITERION = ("--given", "a state", "--when", "an action", "--then", "another")
DEVELOPMENT_ON = "[development]\nenabled = true\n"


def fgraph(argv: Sequence[str], cwd: Path, repo: FakeGit) -> Outcome:
    """Run the command in cwd on the repository of the test."""
    return fgraph_on_fake(argv, cwd, repo)


@pytest.fixture
def repo(tmp_path: Path) -> FakeGit:
    """The repository of the test, its checkout of main at tmp_path / "project"."""
    return FakeGit(tmp_path / "project")


def story(title: str, parent: str | None = None) -> list[str]:
    """The command that adds the Story of that title, under that Feature when one is given."""
    under = [] if parent is None else ["--parent", parent]
    return ["add", "story", title, *CRITERION, *under]


def feature(title: str) -> list[str]:
    """The command that adds the Feature of that title."""
    return ["add", "feature", title, "--criterion", "a developer sees it"]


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
    story("title 1"),
    story("title 2"),
    task("S-0002"),
    feature("feature 1"),
    feature("feature 2"),
    story("title 3", "F-0002"),
    story("title 4", "F-0002"),
    task("S-0003"),
    feature("feature 3"),
    story("title 5", "F-0003"),
    story("title 6", "F-0003"),
    task("S-0005"),
    task("S-0006"),
]


@pytest.fixture
def checkout(repo: FakeGit) -> Path:
    """The checkout of main with the development on, parallel left out, holding RECORD."""
    path = repo.checkout
    (path / ".fgraph").mkdir()
    (path / ".fgraph" / "config.toml").write_text(DEVELOPMENT_ON, encoding="utf-8")
    repo.commit_all(path, "chore: turn the development on")
    for argv in RECORD:
        fgraph(argv, path, repo)
    return path


class TestStatusAsJson:
    @pytest.fixture
    def document(self, checkout: Path, repo: FakeGit) -> dict[str, Any]:
        return json.loads(fgraph(["status", "--format", "json"], checkout, repo).out)

    def test_can_start_lists_the_planned_work_item_and_the_planned_feature(
        self, document: dict[str, Any]
    ) -> None:
        assert document["can_start"] == ["S-0002", "F-0003"]

    def test_next_to_start_is_the_planned_work_item(self, document: dict[str, Any]) -> None:
        assert document["next_to_start"] == "S-0002"


@pytest.mark.parametrize(
    ("item", "message"),
    [
        ("S-0001", "fgraph: error: S-0001 has no Task to start with"),
        ("F-0001", "fgraph: error: F-0001 has no work item in Backlog to start with"),
        ("F-0002", "fgraph: error: F-0002 cannot start: S-0004 has no Task to start with"),
    ],
)
def test_a_start_refused_exits_with_two_and_names_what_it_lacks(
    checkout: Path, item: str, message: str, repo: FakeGit
) -> None:
    refused = fgraph(["start", item], checkout, repo)
    assert (refused.status, refused.err.splitlines()[-1]) == (2, message)


@pytest.mark.parametrize("item", ["S-0002", "F-0003"])
def test_a_start_of_one_planned_whole_exits_with_zero(
    checkout: Path, item: str, repo: FakeGit
) -> None:
    assert fgraph(["start", item], checkout, repo).status == 0
