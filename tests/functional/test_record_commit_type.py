"""The criterion of S-0247: the commit of the record is typed fgraph, the commit of a Task is not.

Run end to end through `run` on the fake of the port of git, tests/functional/fake_git.py; no git
process is started (F-0047#1). The merge of `fgraph land` is read in test_land_merge.py.
"""

from collections.abc import Sequence
from pathlib import Path
from typing import Unpack

import pytest

from tests.functional.command import Effects, Outcome, fgraph_on_fake
from tests.functional.fake_git import FakeGit

pytestmark = pytest.mark.functional

UNCHECKED: Effects = {"run_check": lambda command, directory: 0}

CRITERION = ("--given", "a state", "--when", "an action", "--then", "another")
ADD_STORY = ["add", "story", "Raise the Stories fgraph lists from 0 to 1", *CRITERION]
ADD_TASK = [
    *("add", "task", "a title", "--parent", "S-0001"),
    *("--output", "changed: src/named.py", "--check", "true"),
]
WORKTREE = Path("project.worktrees") / "S-0001-raise-the-stories-fgraph"


def fgraph(argv: Sequence[str], cwd: Path, repo: FakeGit, **effects: Unpack[Effects]) -> Outcome:
    """Run the command in cwd on the repository of the test, given those effects."""
    return fgraph_on_fake(argv, cwd, repo, **effects)


@pytest.fixture
def worktree(tmp_path: Path) -> tuple[Path, FakeGit]:
    """The worktree of a started Story holding the Task T-0001, and the repository."""
    repo = FakeGit(tmp_path / "project")
    record = repo.checkout / ".fgraph"
    record.mkdir(parents=True)
    (record / "config.toml").write_text("[development]\nenabled = true\n", encoding="utf-8")
    repo.commit_all(repo.checkout, "chore: turn the development on")
    for argv in (ADD_STORY, ADD_TASK, ["start", "S-0001"]):
        fgraph(argv, repo.checkout, repo, **UNCHECKED)
    return tmp_path / WORKTREE, repo


def test_the_start_of_a_task_is_committed_as_fgraph(worktree: tuple[Path, FakeGit]) -> None:
    where, repo = worktree
    fgraph(["start", "T-0001"], where, repo, **UNCHECKED)
    assert repo.head(where).message == "fgraph: start T-0001 of S-0001 in the record"


def test_the_commit_of_a_task_keeps_the_type_its_caller_gives(
    worktree: tuple[Path, FakeGit],
) -> None:
    where, repo = worktree
    fgraph(["start", "T-0001"], where, repo, **UNCHECKED)
    (where / "src").mkdir()
    (where / "src" / "named.py").write_text("a change\n", encoding="utf-8")
    fgraph(["commit", "T-0001", "--message", "feat: work"], where, repo, **UNCHECKED)
    assert repo.head(where).message == "feat: work (S-0001, T-0001)"
