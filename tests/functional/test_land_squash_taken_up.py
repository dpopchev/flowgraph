"""A landing taken up under squash completes with no sync; a file main changed still refuses.

Run end to end through `run` on the fake of the port of git, tests/functional/fake_git.py, whose
origin tracks main and refuses a push while `refusing` is set; no git process is started
(F-0047#1). The fake takes a squash up when the branch brings main no change.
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
ADD_STORY = ["add", "story", "Raise the Stories fgraph lists from 0 to 1", *CRITERION]
ADD_TASK = [
    *("add", "task", "a task title", "--parent", "S-0001"),
    *("--output", "work.txt", "--check", "make test"),
]
LAND = ["land", "S-0001", "--message", "feat: land the first Story"]
BRANCHES = "wi/S-0001-*"
WORKTREE = Path("project.worktrees") / "S-0001-raise-the-stories-fgraph"
PUSH = "[delivery]\npush = true\n"
SQUASH = '[development]\nenabled = true\nmerge = "squash"\n'


def fgraph(argv: Sequence[str], cwd: Path, repo: FakeGit, **effects: Unpack[Effects]) -> Outcome:
    """Run the command in cwd on the repository of the test, every check passing."""
    return fgraph_on_fake(argv, cwd, repo, record=False, **{**UNCHECKED, **effects})


def ready(tmp_path: Path, delivery: str, development: str) -> FakeGit:
    """The repository whose main tracks the origin, a started Story ready to land.

    The configuration is committed and pushed before the Story starts, so main holds no commit
    its branch lacks. The work of its one Task is committed on the worktree branch and completed.
    """
    repo = FakeGit(tmp_path / "project")
    checkout = repo.checkout
    config = checkout / ".fgraph" / "config.toml"
    config.parent.mkdir()
    config.write_text(f"{development}{delivery}", encoding="utf-8")
    repo.commit_all(checkout, "chore: set the configuration")
    repo.track("main")
    for argv in (ADD_STORY, ADD_TASK, ["start", "S-0001"]):
        fgraph(argv, checkout, repo)
    worktree = tmp_path / WORKTREE
    fgraph(["start", "T-0001"], worktree, repo)
    (worktree / "work.txt").write_text("the work of the Task\n", encoding="utf-8")
    done = repo.commit_all(worktree, "feat: do the work of the Task")
    fgraph(["complete", "T-0001", "--commit", done], worktree, repo)
    return repo


@pytest.fixture
def repo(tmp_path: Path) -> FakeGit:
    """The squash landing refused at its push, ready to be taken up."""
    repo = ready(tmp_path, PUSH, SQUASH)
    repo.refusing = True
    fgraph(LAND, repo.checkout, repo)
    repo.refusing = False
    return repo


@pytest.fixture
def taken_up(repo: FakeGit) -> Outcome:
    """The squash landing taken up once the origin is back, no sync."""
    return fgraph(LAND, repo.checkout, repo)


def test_a_squash_landing_taken_up_exits_with_zero(taken_up: Outcome) -> None:
    assert taken_up.status == 0


def test_a_squash_landing_taken_up_shows_the_story_under_completed(
    repo: FakeGit, taken_up: Outcome
) -> None:
    shown = fgraph(["show", "S-0001"], repo.checkout, repo).out
    assert "bucket       completed" in shown


def test_a_squash_landing_taken_up_pushes_main_to_the_origin(
    repo: FakeGit, taken_up: Outcome
) -> None:
    assert repo.remote().heads["main"] == repo.heads["main"]


def test_a_squash_landing_is_refused_naming_sync_when_main_changed_another_file(
    tmp_path: Path,
) -> None:
    repo = ready(tmp_path, "", SQUASH)
    (repo.checkout / "notes.txt").write_text("main changed a file of its own\n", encoding="utf-8")
    repo.commit_all(repo.checkout, "docs: change notes", "notes.txt")
    refused = fgraph(LAND, repo.checkout, repo)
    assert (refused.status, "fgraph sync" in refused.err) == (2, True)
