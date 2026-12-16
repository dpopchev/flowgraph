"""The criterion of B-0206: `fgraph land` of a work item completed or removed already says so.

The state on main is read before the branch is looked for, so a branch gone, or kept for a commit
of its own that conflicts with main, changes nothing of what is said. Run end to end on the fake
of the port of git, tests/functional/fake_git.py, and, through a pull request, on the fake of the
tracker of tests/tracker/pushed.py; no git process is started and no socket is opened.
"""

from collections.abc import Sequence
from pathlib import Path

import pytest

from flowgraph.tracker.port import Completed
from tests.functional.command import Outcome, fgraph_on_fake
from tests.functional.fake_git import FakeGit
from tests.functional.land_setup import UNCHECKED
from tests.tracker import landing
from tests.tracker.pushed import FakeTracker

pytestmark = pytest.mark.functional

CRITERION = ("--given", "a state", "--when", "an action", "--then", "another")
ADD_STORY = ["add", "story", "Raise the Stories fgraph lists from 0 to 1", *CRITERION]
ADD_TASK = [
    *("add", "task", "a task title", "--parent", "S-0001"),
    *("--output", "work.txt", "--check", "make test"),
]
LAND = ["land", "S-0001", "--message", "feat: land the first Story"]
REMOVE = ["remove", "S-0001", "--reason", "not needed"]
BLOCK = ["block", "S-0001", "--reason", "waiting", "--waiting-on", "the review"]
BRANCH = "wi/S-0001-raise-the-stories-fgraph"
WORKTREE = Path("project.worktrees") / "S-0001-raise-the-stories-fgraph"
COMPLETED = "fgraph: error: S-0001 is completed already"
REMOVED = "fgraph: error: S-0001 is removed already"


def fgraph(argv: Sequence[str], cwd: Path, repo: FakeGit) -> Outcome:
    """Run the command in cwd on the repository of the test, its checks unrun."""
    return fgraph_on_fake(argv, cwd, repo, **UNCHECKED)


def last(outcome: Outcome) -> str:
    """The last line of the error output; empty for none."""
    return outcome.err.splitlines()[-1] if outcome.err else ""


@pytest.fixture
def repo(tmp_path: Path) -> FakeGit:
    """The repository of the test, its checkout of main at project."""
    return FakeGit(tmp_path / "project")


@pytest.fixture
def started(repo: FakeGit, tmp_path: Path) -> Path:
    """The checkout of main, S-0001 started, its work committed on T-0001 started on its branch."""
    checkout = repo.checkout
    (checkout / ".fgraph").mkdir()
    config = checkout / ".fgraph" / "config.toml"
    config.write_text("[development]\nenabled = true\n", encoding="utf-8")
    repo.commit_all(checkout, "chore: turn the development on")
    for argv in (ADD_STORY, ADD_TASK, ["start", "S-0001"]):
        fgraph(argv, checkout, repo)
    worktree = tmp_path / WORKTREE
    fgraph(["start", "T-0001"], worktree, repo)
    (worktree / "work.txt").write_text("the work of the Task\n", encoding="utf-8")
    repo.commit_all(worktree, "feat: do the work of the Task", "work.txt")
    return checkout


def test_a_land_of_a_story_landed_already_says_it_is_completed_already(
    started: Path, repo: FakeGit, tmp_path: Path
) -> None:
    done = repo.head(tmp_path / WORKTREE).sha
    fgraph(["complete", "T-0001", "--commit", done], tmp_path / WORKTREE, repo)
    fgraph(LAND, started, repo)
    before = repo.heads["main"]
    again = fgraph(LAND, started, repo)
    assert (again.status, again.out, last(again), repo.heads["main"]) == (2, "", COMPLETED, before)


def test_a_land_of_a_story_removed_with_its_branch_gone_says_it_is_removed_already(
    repo: FakeGit,
) -> None:
    checkout = repo.checkout
    (checkout / ".fgraph").mkdir()
    (checkout / ".fgraph" / "config.toml").write_text(
        "[development]\nenabled = true\n", encoding="utf-8"
    )
    repo.commit_all(checkout, "chore: turn the development on")
    for argv in (ADD_STORY, ADD_TASK, ["start", "S-0001"], REMOVE):
        fgraph(argv, checkout, repo)
    before = repo.heads["main"]
    again = fgraph(LAND, checkout, repo)
    assert (again.status, again.out, last(again), repo.heads["main"]) == (2, "", REMOVED, before)
    assert BRANCH not in repo.heads


def test_a_land_of_a_story_removed_with_its_branch_kept_says_it_is_removed_already(
    started: Path, repo: FakeGit, tmp_path: Path
) -> None:
    fgraph(BLOCK, tmp_path / WORKTREE, repo)
    fgraph(REMOVE, started, repo)
    before = repo.heads["main"]
    again = fgraph(LAND, started, repo)
    assert (again.status, again.out, last(again), repo.heads["main"]) == (2, "", REMOVED, before)
    assert BRANCH in repo.heads


def test_a_land_through_a_pull_request_run_after_its_merge_completes_then_says_completed_already(
    tmp_path: Path,
) -> None:
    repo, tracker = FakeGit(tmp_path / "project"), FakeTracker()
    checkout = landing.pushed(tmp_path, repo, tracker)
    landing.fgraph(landing.LAND, checkout, repo, tracker)
    merge = repo.merge_on_origin(landing.BRANCH, "Merge pull request 1")
    tracker.pulls[0] = Completed(landing.URL, merge)
    second = landing.fgraph(landing.LAND, checkout, repo, tracker)
    third = landing.fgraph(landing.LAND, checkout, repo, tracker)
    assert (second.status, second.out.startswith("landed S-0001 at ")) == (0, True)
    assert (third.status, third.out, last(third)) == (2, "", COMPLETED)
