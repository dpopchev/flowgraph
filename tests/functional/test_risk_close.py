"""The criterion of S-0327: a Risk that holds unfinished Tasks is closed by fgraph complete with
resolved, accepted or occurred, its unfinished Tasks removed, its unmerged branch dropped.

Run end to end through `run` on the fake of the port of git (see tests/functional/risk_setup.py).
"""

from pathlib import Path

import pytest

from tests.functional.fake_git import FakeGit, read_tree
from tests.functional.risk_setup import BRANCH, begin, fgraph, plan, task, worktree_of

pytestmark = pytest.mark.functional

RECORD = pytest.mark.xfail(strict=True, reason="S-0327: the close is not written in the record yet")
BRANCH_DROPPED = pytest.mark.xfail(strict=True, reason="S-0327: the branch is not dropped yet")
BUG = ["add", "bug", "A bug", "--observed", "o", "--expected", "e", "--steps", "s"]
FILED = [*BUG, "--seen-on", "0.60.0", "--filed-during", "R-0001"]
CLOSE = ["complete", "R-0001", "--decision", "gone"]
ANSWERS = ["resolved", "accepted", "occurred"]


def close(answer: str) -> list[str]:
    """The complete of R-0001 that closes it with that answer."""
    return [*CLOSE, "--answer", answer]


@pytest.fixture
def repo(tmp_path: Path) -> FakeGit:
    """The repository of the test, its checkout of main at project."""
    return FakeGit(tmp_path / "project")


@pytest.fixture
def backlog(repo: FakeGit) -> Path:
    """The checkout of main, R-0001 in Backlog with two Tasks and a Bug filed during it."""
    planned = plan(repo)
    fgraph(task("R-0001", "Write the lock", "lock.txt"), planned, repo)
    fgraph(FILED, planned, repo)
    return planned


@pytest.fixture
def started(backlog: Path, repo: FakeGit) -> Path:
    """R-0001 started: T-0001 completed in its worktree, T-0002 started, T-0003 in Backlog."""
    fgraph(task("R-0001", "Write the seal", "seal.txt"), backlog, repo)
    begin(backlog, repo)
    worktree = worktree_of(backlog)
    fgraph(["complete", "T-0001", "--commit", repo.head(worktree).sha], worktree, repo)
    fgraph(["start", "T-0002"], worktree, repo)
    return backlog


def shown(checkout: Path, repo: FakeGit) -> str:
    """What fgraph show prints of R-0001 on main."""
    return fgraph(["show", "R-0001"], checkout, repo).out


@BRANCH_DROPPED
def test_the_close_of_a_started_risk_prints_its_branch_with_the_sha_of_its_last_commit(
    started: Path, repo: FakeGit
) -> None:
    sha = repo.at(BRANCH).sha[:7]
    closed = fgraph(close("resolved"), started, repo)
    dropped = f"dropped branch {BRANCH} at {sha}: git branch {BRANCH} {sha} makes it again\n"
    assert (closed.status, closed.out) == (0, f"completed R-0001\n{dropped}")


@BRANCH_DROPPED
def test_the_close_of_a_started_risk_drops_its_worktree_and_its_branch(
    started: Path, repo: FakeGit
) -> None:
    fgraph(close("resolved"), started, repo)
    assert (BRANCH in repo.heads, worktree_of(started) in repo.worktrees) == (False, False)


@RECORD
def test_the_close_of_a_started_risk_writes_the_record_of_main_alone_and_merges_nothing(
    started: Path, repo: FakeGit
) -> None:
    before = repo.heads["main"]
    fgraph(close("resolved"), started, repo)
    assert (repo.changed_files(repo.heads["main"]), repo.at("main").parents) == (
        [".fgraph/items/R-0001.toml"],
        (before,),
    )


def test_the_close_of_a_started_risk_keeps_its_completed_task_completed(
    started: Path, repo: FakeGit
) -> None:
    fgraph(close("resolved"), started, repo)
    task_one = shown(started, repo).split("T-0002")[0]
    assert "bucket           completed" in task_one


@RECORD
def test_the_close_of_a_started_risk_removes_its_started_and_its_backlog_task_for_the_close(
    started: Path, repo: FakeGit
) -> None:
    fgraph(close("resolved"), started, repo)
    reason = "reason           R-0001 is closed as resolved"
    assert shown(started, repo).count(reason) == 2


@RECORD
def test_the_close_of_a_started_risk_keeps_its_decision_and_its_answer(
    started: Path, repo: FakeGit
) -> None:
    fgraph(close("resolved"), started, repo)
    assert "gone (answer resolved)" in shown(started, repo)


@RECORD
@pytest.mark.parametrize("answer", ["accepted", "occurred"])
def test_the_answers_accepted_and_occurred_close_a_started_risk_the_same_way(
    answer: str, started: Path, repo: FakeGit
) -> None:
    closed = fgraph(close(answer), started, repo)
    assert (closed.status, f"answer       {answer}" in shown(started, repo)) == (0, True)


@BRANCH_DROPPED
@pytest.mark.parametrize("answer", ["accepted", "occurred"])
def test_the_answers_accepted_and_occurred_drop_the_branch_of_a_started_risk_too(
    answer: str, started: Path, repo: FakeGit
) -> None:
    fgraph(close(answer), started, repo)
    assert BRANCH not in repo.heads


def test_occurred_with_no_bug_or_story_filed_is_refused_with_main_and_the_branch_where_they_were(
    started: Path, repo: FakeGit
) -> None:
    fgraph(["remove", "B-0001", "--reason", "no"], started, repo)
    before = (repo.heads["main"], read_tree(started / ".fgraph"))
    refused = fgraph(close("occurred"), started, repo)
    assert (
        refused.status,
        BRANCH in repo.heads,
        (repo.heads["main"], read_tree(started / ".fgraph")),
    ) == (
        2,
        True,
        before,
    )


def test_the_answer_mitigated_is_refused_while_a_task_is_unfinished_with_nothing_changed(
    started: Path, repo: FakeGit
) -> None:
    before = (repo.heads["main"], read_tree(started / ".fgraph"), set(repo.worktrees))
    refused = fgraph(close("mitigated"), started, repo)
    after = (repo.heads["main"], read_tree(started / ".fgraph"), set(repo.worktrees))
    assert (refused.status, BRANCH in repo.heads, after) == (2, True, before)


@pytest.mark.parametrize("answer", ANSWERS)
def test_any_answer_is_refused_while_the_worktree_holds_an_uncommitted_change(
    answer: str, started: Path, repo: FakeGit
) -> None:
    (worktree_of(started) / "notes.txt").write_text("not committed\n", encoding="utf-8")
    before = (repo.heads["main"], read_tree(started / ".fgraph"), set(repo.worktrees))
    refused = fgraph(close(answer), started, repo)
    after = (repo.heads["main"], read_tree(started / ".fgraph"), set(repo.worktrees))
    assert (refused.status, BRANCH in repo.heads, after) == (2, True, before)


@RECORD
def test_the_refusal_of_an_uncommitted_change_names_the_file(started: Path, repo: FakeGit) -> None:
    (worktree_of(started) / "notes.txt").write_text("not committed\n", encoding="utf-8")
    refused = fgraph(close("resolved"), started, repo)
    assert "holds changes not committed: notes.txt" in refused.err


@RECORD
@pytest.mark.parametrize("answer", ANSWERS)
def test_a_risk_in_backlog_that_holds_tasks_is_closed_with_each_answer_and_no_branch_to_drop(
    answer: str, backlog: Path, repo: FakeGit
) -> None:
    closed = fgraph(close(answer), backlog, repo)
    assert (closed.status, closed.out, shown(backlog, repo).count("bucket           removed")) == (
        0,
        "completed R-0001\n",
        2,
    )


@RECORD
def test_a_blocked_risk_is_refused_as_blocked_with_its_branch_where_it_was(
    started: Path, repo: FakeGit
) -> None:
    worktree = worktree_of(started)
    fgraph(["block", "R-0001", "--reason", "r", "--waiting-on", "x"], worktree, repo)
    refused = fgraph(close("resolved"), started, repo)
    assert (refused.status, refused.err.splitlines()[-1], BRANCH in repo.heads) == (
        2,
        "fgraph: error: R-0001 is blocked: unblock it first",
        True,
    )


@RECORD
def test_a_risk_whose_worktree_is_gone_and_whose_branch_is_not_is_refused_naming_the_branch(
    started: Path, repo: FakeGit
) -> None:
    repo.remove_worktree(worktree_of(started))
    refused = fgraph(close("resolved"), started, repo)
    assert (refused.status, f"{BRANCH} has no worktree" in refused.err) == (2, True)


@RECORD
def test_a_risk_whose_worktree_and_branch_are_gone_is_closed_from_the_copy_of_main(
    started: Path, repo: FakeGit
) -> None:
    repo.remove_worktree(worktree_of(started))
    repo.delete_branch(BRANCH)
    closed = fgraph(close("resolved"), started, repo)
    assert (closed.status, closed.out) == (0, "completed R-0001\n")
