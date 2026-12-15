"""The close of a Risk starts no other work item of its Feature, and completes the Feature it ends.

Run end to end through `run` on the fake of the port of git, tests/functional/fake_git.py; no git
process is started (F-0047#1). A Risk is no work item of its Feature (B-0201).
"""

from collections.abc import Sequence
from pathlib import Path

import pytest

from tests.functional.command import Outcome, fgraph_on_fake
from tests.functional.fake_git import FakeGit

pytestmark = pytest.mark.functional

CRITERION = ("--given", "a state", "--when", "an action", "--then", "another")
DEVELOPMENT = "[development]\nenabled = true\n"
FEATURE = ["add", "feature", "A feature", "--criterion", "it holds"]
FIRST = ["add", "story", "A story", *CRITERION, "--complexity", "low", "--parent", "F-0001"]
SECOND = ["add", "story", "Second", *CRITERION, "--complexity", "low", "--parent", "F-0001"]
RISK = [
    "add",
    "risk",
    "The cache goes stale",
    "--trigger",
    "a stale read",
    "--impact",
    "wrong output",
    "--complexity",
    "low",
    "--parent",
    "F-0001",
]
CLOSE = ["complete", "R-0001", "--answer", "resolved", "--decision", "the cause is gone"]


def fgraph(argv: Sequence[str], cwd: Path, repo: FakeGit) -> Outcome:
    """Run the command in cwd on the fake git of the repository."""
    return fgraph_on_fake(argv, cwd, repo)


def task(parent: str, output: str) -> list[str]:
    """The command that adds a Task with a check to the Story of that id."""
    named = ["--parent", parent, "--output", output, "--check", "make"]
    return ["add", "task", f"Write {output}", *named]


def plan(repo: FakeGit) -> Path:
    """The checkout of main, the development on, a Feature of two Stories and a Risk under it."""
    checkout = repo.checkout
    record = checkout / ".fgraph"
    record.mkdir()
    (record / "config.toml").write_text(DEVELOPMENT, encoding="utf-8")
    repo.commit_all(checkout, "chore: turn the development on")
    for argv in (
        FEATURE,
        [*FIRST, "--realizes", "1"],
        task("S-0001", "a.txt"),
        SECOND,
        task("S-0002", "b.txt"),
        RISK,
    ):
        assert fgraph(argv, checkout, repo).status == 0, argv
    return checkout


def test_the_close_of_a_risk_starts_no_other_work_item_of_its_feature(
    tmp_path: Path,
) -> None:
    repo = FakeGit(tmp_path / "project")
    checkout = plan(repo)
    assert fgraph(["start", "F-0001"], checkout, repo).status == 0
    closed = fgraph(CLOSE, checkout, repo)
    assert (closed.status, closed.out) == (0, "completed R-0001\n")
    assert [name for name in repo.heads if name.startswith("wi/")] == ["wi/S-0001-a-story"]


def test_the_close_of_the_last_risk_of_a_started_feature_completes_it(tmp_path: Path) -> None:
    repo = FakeGit(tmp_path / "project")
    checkout = plan(repo)
    assert fgraph(["start", "F-0001"], checkout, repo).status == 0
    assert fgraph(["remove", "S-0001", "--reason", "not needed"], checkout, repo).status == 0
    assert fgraph(["remove", "S-0002", "--reason", "not needed"], checkout, repo).status == 0
    closed = fgraph(CLOSE, checkout, repo)
    assert (closed.status, closed.out) == (0, "completed R-0001\ncompleted F-0001\n")
