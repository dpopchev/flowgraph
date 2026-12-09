"""A line noted on the branch of a started work item is checked against the terms of main.

A term is written on main alone, so a term added on main after the branch was cut is accepted there.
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
ADD_STORY = ["add", "story", "Raise the Stories fgraph lists from 0 to 1", *CRITERION]
WORKTREE = Path("project.worktrees") / "S-0001-raise-the-stories-fgraph"
NOTE_LANE = ["note", "S-0001", "--finding", "a lane is one item", "--about", "lane"]


def fgraph(argv: Sequence[str], cwd: Path, repo: FakeGit, **effects: Unpack[Effects]) -> Outcome:
    """Run the command in cwd on the repository of the test, given those effects."""
    return fgraph_on_fake(argv, cwd, repo, **effects)


@pytest.fixture
def repo(tmp_path: Path) -> FakeGit:
    """The repository of the test, its checkout of main at tmp_path / "project"."""
    return FakeGit(tmp_path / "project")


@pytest.fixture
def checkout(repo: FakeGit) -> Path:
    """The checkout of main and the worktree of started S-0001; the term lane is added after.

    The term lane is on main alone: the branch of the worktree was cut before it.
    """
    path = repo.checkout
    (path / ".fgraph").mkdir(parents=True)
    config = path / ".fgraph" / "config.toml"
    config.write_text("[development]\nenabled = true\n", encoding="utf-8")
    repo.commit_all(path, "chore: turn the development on")
    after = ["add", "term", "lane", "--means", "one work item in its own worktree"]
    for argv in (ADD_STORY, ADD_TASK, ["start", "S-0001"], after):
        fgraph(argv, path, repo)
    return path


class TestALineNotedOnTheBranchAboutATermAddedOnMainAfterIt:
    @pytest.fixture
    def noted(self, checkout: Path, tmp_path: Path, repo: FakeGit) -> Outcome:
        return fgraph(NOTE_LANE, tmp_path / WORKTREE, repo)

    def test_note_exits_with_zero(self, noted: Outcome) -> None:
        assert noted.status == 0

    def test_show_of_the_work_item_there_lists_the_line_with_the_term(
        self, noted: Outcome, tmp_path: Path, repo: FakeGit
    ) -> None:
        shown = fgraph(["show", "S-0001"], tmp_path / WORKTREE, repo)
        assert (
            "  finding  2026-01-01 UTC  S-0001#1  a lane is one item  (about lane)\n" in shown.out
        )


def test_a_term_that_main_holds_none_of_is_refused_on_the_branch(
    checkout: Path, tmp_path: Path, repo: FakeGit
) -> None:
    refused = fgraph([*NOTE_LANE[:-1], "nope"], tmp_path / WORKTREE, repo)
    assert (refused.status, refused.err.splitlines()[-1]) == (
        2,
        "fgraph: error: no term 'nope' in the record: add it with fgraph add term",
    )
