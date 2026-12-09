"""The expected of S-0209: fgraph goal takes several Feature ids and prints the one line.

Run end to end through `run` on the fake of the port of git, tests/functional/fake_git.py; no git
process is started (F-0047#1).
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
FEATURE = ["add", "feature", "a feature title", "--criterion", "a developer sees it"]
LINE_START = (
    "/goal Develop F-0001 and F-0002 until fgraph show F-0001 lists S-0001 completed and "
    "fgraph show F-0002 lists S-0002 completed, or stop after 8 hours."
)


def fgraph(argv: Sequence[str], cwd: Path, repo: FakeGit, **effects: Unpack[Effects]) -> Outcome:
    """Run the command in cwd on the repository of the test, given those effects."""
    return fgraph_on_fake(argv, cwd, repo, **effects)


@pytest.fixture
def repo(tmp_path: Path) -> FakeGit:
    """The repository of the test, its checkout of main at tmp_path / "project"."""
    return FakeGit(tmp_path / "project")


def story(title: str, parent: str) -> list[str]:
    return ["add", "story", title, *CRITERION, "--parent", parent, "--complexity", "low"]


def task(parent: str) -> list[str]:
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


@pytest.fixture
def checkout(repo: FakeGit) -> Path:
    """Driven by an agent: F-0001 holds S-0001 and F-0002 holds S-0002, each planned."""
    path = repo.checkout
    (path / ".fgraph").mkdir()
    (path / ".fgraph" / "config.toml").write_text(DRIVEN_BY_AN_AGENT, encoding="utf-8")
    repo.commit_all(path, "chore: turn the development on")
    commands = [
        FEATURE,
        FEATURE,
        story("title 1", "F-0001"),
        story("title 2", "F-0002"),
        task("S-0001"),
        task("S-0002"),
    ]
    for argv in commands:
        made = fgraph(argv, path, repo)
        assert made.status == 0, f"{' '.join(argv)}: {made.err}"
    return path


def test_two_features_print_one_line_naming_both(checkout: Path, repo: FakeGit) -> None:
    printed = fgraph(["goal", "F-0001", "F-0002"], checkout, repo)
    assert (printed.status, printed.out.startswith(LINE_START)) == (0, True)


def test_one_id_named_twice_is_refused_with_two(checkout: Path, repo: FakeGit) -> None:
    refused = fgraph(["goal", "F-0001", "F-0001"], checkout, repo)
    assert (refused.status, refused.out) == (2, "")


def test_one_id_named_twice_is_refused_naming_it(checkout: Path, repo: FakeGit) -> None:
    refused = fgraph(["goal", "F-0001", "F-0002", "F-0001"], checkout, repo)
    assert "F-0001" in refused.err.splitlines()[-1]
