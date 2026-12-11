"""A guard of the criterion of S-0283, its third rule: a gate that fails approves nothing.

Under approver agent a first landing whose gate fails, or whose work item cannot complete,
exits non-zero and asks the tracker for no pull request, no approval and no completion; the
origin holds no branch, main is where it was and the work item stays in progress.
"""

from pathlib import Path

import pytest

from flowgraph.cli import read_config
from tests.functional.command import Outcome, fgraph_on_fake
from tests.functional.fake_git import FakeGit
from tests.functional.test_land_tracker_approve import AGENT, _under_agent
from tests.functional.test_land_tracker_open import BRANCH, LAND, WORKTREE, fgraph, pushed
from tests.tracker.pushed import FakeTracker

pytestmark = pytest.mark.functional


@pytest.fixture
def repo(tmp_path: Path) -> FakeGit:
    """The repository of the test, its checkout of main at project."""
    return FakeGit(tmp_path / "project")


@pytest.fixture
def tracker() -> FakeTracker:
    """The fake tracker the record is pushed to."""
    return FakeTracker()


@pytest.fixture
def checkout(tmp_path: Path, repo: FakeGit, tracker: FakeTracker) -> Path:
    """The checkout ready to land under approver agent."""
    path = pushed(tmp_path, repo, tracker)
    _under_agent(path, repo)
    return path


def failing_gate(checkout: Path, repo: FakeGit, tracker: FakeTracker) -> Outcome:
    """The landing run with a gate set and exiting 1."""
    config = checkout / ".fgraph" / "config.toml"
    config.write_text(
        config.read_text("utf-8").replace(AGENT, AGENT + 'gate = "make check"\n'), encoding="utf-8"
    )
    repo.commit_all(checkout, "chore: a gate", ".fgraph/config.toml")
    repo.track("main")
    return fgraph_on_fake(
        LAND,
        checkout,
        repo,
        record=False,
        load_config=read_config,
        open_tracker=tracker.open,
        run_gate=lambda command, directory: 1,
    )


def unfinished(checkout: Path, repo: FakeGit, tracker: FakeTracker, tmp_path: Path) -> Outcome:
    """The landing run with a Task of the work item not completed."""
    added = [
        "add",
        "task",
        "another",
        "--parent",
        "S-0001",
        "--output",
        "x.txt",
        "--check",
        "make test",
    ]
    worktree = tmp_path / WORKTREE
    fgraph(added, worktree, repo, tracker)
    repo.commit_all(worktree, "chore: another Task", ".fgraph")
    return fgraph(LAND, checkout, repo, tracker)


def test_a_failing_gate_exits_non_zero(checkout: Path, repo: FakeGit, tracker: FakeTracker) -> None:
    assert failing_gate(checkout, repo, tracker).status != 0


def test_a_failing_gate_asks_the_tracker_for_nothing(
    checkout: Path, repo: FakeGit, tracker: FakeTracker
) -> None:
    failing_gate(checkout, repo, tracker)
    assert (tracker.asked, tracker.calls) == ([], [])


def test_a_failing_gate_leaves_the_origin_without_the_branch(
    checkout: Path, repo: FakeGit, tracker: FakeTracker
) -> None:
    failing_gate(checkout, repo, tracker)
    assert BRANCH not in repo.remote().heads


def test_a_failing_gate_leaves_main_and_the_story_where_they_were(
    checkout: Path, repo: FakeGit, tracker: FakeTracker
) -> None:
    failing_gate(checkout, repo, tracker)
    before = repo.heads["main"]
    shown = fgraph(["show", "S-0001"], checkout, repo, tracker).out.splitlines()[1]
    assert (repo.heads["main"], shown) == (before, "  bucket       in-progress")


def test_a_task_not_completed_asks_the_tracker_for_nothing(
    checkout: Path, repo: FakeGit, tracker: FakeTracker, tmp_path: Path
) -> None:
    outcome = unfinished(checkout, repo, tracker, tmp_path)
    assert (outcome.status != 0, tracker.asked, tracker.calls, BRANCH in repo.remote().heads) == (
        True,
        [],
        [],
        False,
    )
