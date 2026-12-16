"""The complete of a Risk is refused for its own state, before a commit is asked, and a started
Risk is read where its Tasks are written (B-0207).

Run end to end on the fake of the port of git (see tests/functional/risk_setup.py), the
development on, so that a complete asks a commit.
"""

from pathlib import Path

import pytest

from tests.functional.fake_git import FakeGit
from tests.functional.risk_setup import (
    begin,
    fgraph,
    finish,
    last,
    plan,
    task,
    worktree_of,
)

pytestmark = pytest.mark.functional

MITIGATED = ["complete", "R-0001", "--answer", "mitigated", "--decision", "d"]
RESOLVED = ["complete", "R-0001", "--answer", "resolved", "--decision", "d"]
NEEDS_COMMIT = (
    "R-0001 is completed with --commit: the development is on, development.enabled = true"
)
BLOCK = ["block", "R-0001", "--reason", "waiting", "--waiting-on", "the review"]


@pytest.fixture
def repo(tmp_path: Path) -> FakeGit:
    """The repository of the test, its checkout of main at project."""
    return FakeGit(tmp_path / "project")


def with_commit(argv: list[str], repo: FakeGit, started: Path) -> list[str]:
    """The command given the last commit of the worktree of R-0001."""
    return [*argv, "--commit", repo.head(worktree_of(started)).sha]


@pytest.fixture
def half(repo: FakeGit) -> Path:
    """R-0001 started: T-0001 completed in its worktree, T-0002 in Backlog there."""
    planned = plan(repo)
    fgraph(task("R-0001", "Write the second", "second.txt"), planned, repo)
    return finish(begin(planned, repo), repo)


@pytest.mark.parametrize("given", [False, True], ids=["no commit", "a commit"])
def test_mitigated_of_a_started_risk_names_the_task_its_worktree_holds_open(
    given: bool, half: Path, repo: FakeGit
) -> None:
    argv = with_commit(MITIGATED, repo, half) if given else MITIGATED
    refused = fgraph(argv, half, repo)
    assert (refused.status, refused.out, last(refused)) == (
        2,
        "",
        "fgraph: error: R-0001 has Tasks to complete first: T-0002",
    )


@pytest.mark.parametrize("answer", [MITIGATED, RESOLVED], ids=["mitigated", "resolved"])
def test_a_completed_risk_is_refused_as_completed_already_with_no_commit_given(
    answer: list[str], repo: FakeGit
) -> None:
    planned = plan(repo)
    fgraph(RESOLVED, planned, repo)
    refused = fgraph(answer, planned, repo)
    assert (refused.status, last(refused)) == (2, "fgraph: error: R-0001 is completed already")


@pytest.mark.parametrize("answer", [MITIGATED, RESOLVED], ids=["mitigated", "resolved"])
def test_a_removed_risk_is_refused_as_removed_already_with_no_commit_given(
    answer: list[str], repo: FakeGit
) -> None:
    planned = plan(repo)
    fgraph(["remove", "R-0001", "--reason", "not needed"], planned, repo)
    refused = fgraph(answer, planned, repo)
    assert (refused.status, last(refused)) == (2, "fgraph: error: R-0001 is removed already")


@pytest.mark.parametrize("given", [False, True], ids=["no commit", "a commit"])
def test_a_blocked_risk_is_refused_as_blocked_with_or_without_a_commit(
    given: bool, half: Path, repo: FakeGit
) -> None:
    fgraph(BLOCK, worktree_of(half), repo)
    argv = with_commit(MITIGATED, repo, half) if given else MITIGATED
    refused = fgraph(argv, half, repo)
    assert (refused.status, last(refused)) == (
        2,
        "fgraph: error: R-0001 is blocked: unblock it first",
    )


def test_mitigated_of_a_started_risk_with_every_task_completed_still_asks_a_commit(
    repo: FakeGit,
) -> None:
    started = finish(begin(plan(repo), repo), repo)
    refused = fgraph(MITIGATED, started, repo)
    assert (refused.status, last(refused)) == (2, f"fgraph: error: {NEEDS_COMMIT}")
