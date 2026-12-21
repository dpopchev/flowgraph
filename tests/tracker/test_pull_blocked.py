"""fgraph tracker pull blocks the started work item whose counterpart was tagged blocked, its
reason naming who and when, in the file its worktree holds; the tag taken off unblocks it at the
next pull, and a block made in the record is left as it is."""

from dataclasses import replace
from pathlib import Path

import pytest

from tests.functional.fake_git import FakeGit
from tests.tracker.moved import now, pull, pushed, shown
from tests.tracker.pushed import FakeTracker
from tests.tracker.started import BRANCH, ITEM_FILE, run, worktree

pytestmark = pytest.mark.command

TAGGED = now(started_tags="story; blocked")


@pytest.fixture
def repo(tmp_path: Path) -> FakeGit:
    return pushed(tmp_path)


def test_it_says_the_started_item_is_blocked(repo: FakeGit) -> None:
    outcome = pull(repo, FakeTracker(seen=TAGGED))
    assert (outcome.status, outcome.out) == (0, "S-0001\tAB#2\tblocked\tblocked\n")


def test_the_block_names_who_and_when(repo: FakeGit) -> None:
    pull(repo, FakeTracker(seen=TAGGED))
    reason = "  reason       AB#2 was tagged blocked in the tracker by Ada at 2026-12-11 10:00\n"
    assert reason in shown(repo, "S-0001")


def test_the_block_waits_on_the_tracker(repo: FakeGit) -> None:
    pull(repo, FakeTracker(seen=TAGGED))
    assert "the tracker" in shown(repo, "S-0001").split("waiting on", 1)[-1]


def test_the_block_is_one_commit_of_the_branch(repo: FakeGit) -> None:
    before = repo.heads[BRANCH]
    pull(repo, FakeTracker(seen=TAGGED))
    head = repo.heads[BRANCH]
    assert (head != before, repo.files_of(head)) == (True, [ITEM_FILE])


def test_the_tag_taken_off_unblocks_it_at_the_next_pull(repo: FakeGit) -> None:
    pull(repo, FakeTracker(seen=TAGGED))
    outcome = pull(repo, FakeTracker(seen=now()))
    assert (outcome.out, "blocked" in shown(repo, "S-0001").splitlines()[1]) == (
        "S-0001\tAB#2\tunblocked\tblocked\n",
        False,
    )


def test_a_block_made_in_the_record_is_left_blocked(repo: FakeGit) -> None:
    block = ["block", "S-0001", "--reason", "a reason", "--waiting-on", "Bo"]
    run(block, worktree(repo), repo, FakeTracker())
    outcome = pull(repo, FakeTracker(seen=now()))
    assert (outcome.out, "a reason" in shown(repo, "S-0001")) == (
        "the record and the tracker are in step\n",
        True,
    )


def test_an_item_in_backlog_tagged_blocked_is_asked(repo: FakeGit) -> None:
    held = now()
    tagged = (*held[:2], replace(held[2], tags="story; blocked"))
    assert pull(repo, FakeTracker(seen=tagged)).out == (
        "S-0002  AB#3  blocked  changed in the tracker by Ada on 2026-12-11 10:00\n"
        "<<<<<<< record\nno\n=======\nyes\n>>>>>>> tracker\n"
        "keep the record:   fgraph tracker pull S-0002 --keep\n"
        "\n1 item asked: S-0002\n"
    )
