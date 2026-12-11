"""fgraph tracker push on main keeps the name of a started work item in the file its worktree holds.

The name of the counterpart of S-0001, started with F-0001, is written in its file in the
worktree of its branch, one commit there, so the push is not refused after the counterparts are
created and a second push creates none (B-0162).
"""

from pathlib import Path

import pytest

from tests.functional.command import Outcome
from tests.functional.fake_git import FakeGit
from tests.tracker.pushed import FakeTracker
from tests.tracker.started import BRANCH, ITEM_FILE, PUSH, run, started, worktree

pytestmark = pytest.mark.command

NAMED = "  external name AB#2\n"
HELD = b'external_name = "AB#2"'


@pytest.fixture
def repo(tmp_path: Path) -> FakeGit:
    """The repository with F-0001 and S-0001 started."""
    return started(tmp_path)


@pytest.fixture
def pushed(repo: FakeGit) -> Outcome:
    """The outcome of the first push on main."""
    return run(PUSH, repo.checkout, repo, FakeTracker())


def test_the_push_on_main_exits_0(pushed: Outcome) -> None:
    assert pushed.status == 0


def test_show_on_main_prints_the_name_of_the_started_story(pushed: Outcome, repo: FakeGit) -> None:
    shown = run(["show", "S-0001"], repo.checkout, repo, FakeTracker()).out
    assert NAMED in shown


def test_show_in_the_worktree_prints_the_name_of_the_started_story(
    pushed: Outcome, repo: FakeGit
) -> None:
    shown = run(["show", "S-0001"], worktree(repo), repo, FakeTracker()).out
    assert NAMED in shown


def test_the_head_of_the_branch_holds_the_name_in_the_file_of_the_story(
    pushed: Outcome, repo: FakeGit
) -> None:
    assert HELD in repo.at(BRANCH).tree[ITEM_FILE]


def test_nothing_is_left_uncommitted_in_the_worktree(pushed: Outcome, repo: FakeGit) -> None:
    assert repo.uncommitted(worktree(repo)) == []


def test_a_second_push_creates_no_counterpart(pushed: Outcome, repo: FakeGit) -> None:
    again = FakeTracker()
    run(PUSH, repo.checkout, repo, again)
    assert again.created == []


def test_a_second_push_moves_neither_main_nor_the_branch(pushed: Outcome, repo: FakeGit) -> None:
    before = (repo.heads["main"], repo.heads[BRANCH])
    run(PUSH, repo.checkout, repo, FakeTracker())
    assert (repo.heads["main"], repo.heads[BRANCH]) == before


def test_a_block_in_the_worktree_after_the_push_steps_the_story_blocked(
    pushed: Outcome, repo: FakeGit
) -> None:
    tracker = FakeTracker()
    block = ["block", "S-0001", "--reason", "a reason", "--waiting-on", "the developer"]
    run(block, worktree(repo), repo, tracker)
    assert [(each.name, each.blocked) for each in tracker.stepped] == [("AB#2", True)]


def test_after_the_landing_the_file_of_main_holds_the_name(pushed: Outcome, repo: FakeGit) -> None:
    where = worktree(repo)
    run(["start", "T-0001"], where, repo, FakeTracker())
    (where / "work.txt").write_text("the work of the Task\n", encoding="utf-8")
    done = repo.commit_all(where, "feat: do the work of the Task")
    run(["complete", "T-0001", "--commit", done], where, repo, FakeTracker())
    run(["land", "S-0001", "--message", "feat: land S-0001"], repo.checkout, repo, FakeTracker())
    assert HELD in (repo.checkout / ITEM_FILE).read_bytes()
