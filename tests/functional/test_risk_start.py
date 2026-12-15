"""The criterion of S-0320, its start: a Risk takes Tasks, is started by its id and listed.

Run end to end through `run` on the fake of the port of git (see tests/functional/risk_setup.py).
Each test that fails on main is marked pytest.mark.xfail(strict=True) by the step of S-0320 that
makes it pass, and that step takes the mark off.
"""

from pathlib import Path

import pytest

from tests.functional.fake_git import FakeGit
from tests.functional.risk_setup import (
    BRANCH,
    RISK,
    STORY,
    begin,
    fgraph,
    last,
    plan,
    runs,
    task,
    worktree_of,
)

pytestmark = pytest.mark.functional

ADDS = pytest.mark.xfail(strict=True, reason="S-0320: add task takes a Risk")
STARTS = pytest.mark.xfail(strict=True, reason="S-0320: start takes a Risk and status lists it")


@pytest.fixture
def repo(tmp_path: Path) -> FakeGit:
    """The repository of the test, its checkout of main at project."""
    return FakeGit(tmp_path / "project")


@pytest.fixture
def planned(repo: FakeGit) -> Path:
    """The checkout of main, the development on, a Risk of complexity low with one Task."""
    return plan(repo)


@pytest.fixture
def started(planned: Path, repo: FakeGit) -> Path:
    """The checkout of main, R-0001 started, its Task started and its work committed."""
    return begin(planned, repo)


@ADDS
def test_add_task_takes_a_risk_and_show_lists_it(planned: Path, repo: FakeGit) -> None:
    added = fgraph(task("R-0001", "Second"), planned, repo)
    shown = fgraph(["show", "R-0001"], planned, repo)
    assert (added.out, added.status, "Tasks (2)" in shown.out) == (
        "added T-0002 to R-0001\n",
        0,
        True,
    )


@STARTS
def test_the_start_of_a_risk_makes_its_branch_and_its_worktree(
    planned: Path, repo: FakeGit
) -> None:
    started = fgraph(["start", "R-0001"], planned, repo)
    worktree = worktree_of(planned)
    assert (started.status, started.out.splitlines()[0], started.out.endswith(f"{worktree}\n")) == (
        0,
        "started R-0001",
        True,
    )
    assert (BRANCH in repo.heads, worktree.is_dir()) == (True, True)


@STARTS
def test_a_risk_with_no_task_is_refused_at_the_start(planned: Path, repo: FakeGit) -> None:
    fgraph([*RISK[:2], "No Task", *RISK[3:], "--complexity", "low"], planned, repo)
    before = repo.heads["main"]
    refused = fgraph(["start", "R-0002"], planned, repo)
    assert (refused.status, last(refused), repo.heads["main"]) == (
        2,
        "fgraph: error: R-0002 has no Task to start with",
        before,
    )


@STARTS
def test_status_lists_a_started_risk_in_progress_and_counts_it(
    started: Path, repo: FakeGit
) -> None:
    listed = fgraph(["status"], started, repo)
    assert listed.out == (
        "Backlog (0)\nIn Progress (1)\n  R-0001  0/1 T  The cache goes stale\n"
        "    => T-0001  Write the key\nCompleted (0)\n"
    )


@STARTS
def test_a_started_risk_counts_against_limits_started(planned: Path, repo: FakeGit) -> None:
    runs(
        planned,
        repo,
        STORY,
        task("S-0001", output="s.txt"),
        ["config", "set", "limits.started", "1"],
    )
    fgraph(["amend", "S-0001", "--complexity", "low"], planned, repo)
    fgraph(["start", "R-0001"], planned, repo)
    refused = fgraph(["start", "S-0001"], planned, repo)
    assert (refused.status, last(refused)) == (
        2,
        "fgraph: error: S-0001 cannot start: limits.started = 1, started already: R-0001",
    )


@ADDS
def test_a_start_with_no_id_never_starts_a_risk(planned: Path, repo: FakeGit) -> None:
    refused = fgraph(["start"], planned, repo)
    listed = fgraph(["status"], planned, repo).out
    assert (refused.status, last(refused), "In Progress (0)" in listed) == (
        2,
        "fgraph: error: nothing to start: the Backlog is empty",
        True,
    )


@ADDS
def test_a_landing_of_another_item_never_starts_a_risk(planned: Path, repo: FakeGit) -> None:
    runs(planned, repo, [*STORY, "--complexity", "low"], task("S-0001", "Other", "s.txt"))
    fgraph(["start", "S-0001"], planned, repo)
    worktree = worktree_of(planned, "S-0001-a-story")
    fgraph(["start", "T-0002"], worktree, repo)
    (worktree / "s.txt").write_text("k\n", encoding="utf-8")
    sha = repo.commit_all(worktree, "feat: k", "s.txt")
    fgraph(["complete", "T-0002", "--commit", sha], worktree, repo)
    landed = fgraph(["land", "S-0001", "--message", "feat: story"], planned, repo)
    assert (landed.status, "R-0001" in landed.out, BRANCH in repo.heads) == (0, False, False)


@STARTS
def test_a_risk_under_a_feature_that_completed_is_started(planned: Path, repo: FakeGit) -> None:
    under = ["--parent", "F-0001", "--complexity", "low"]
    feature = ["add", "feature", "A feature", "--criterion", "it holds"]
    runs(planned, repo, feature, [*STORY, *under], task("S-0001", "Own", "a.txt"))
    runs(planned, repo, [*RISK, *under], task("R-0002", "Risk task"), ["start", "F-0001"])
    worktree = worktree_of(planned, "S-0001-a-story")
    fgraph(["start", "T-0002"], worktree, repo)
    (worktree / "a.txt").write_text("a\n", encoding="utf-8")
    sha = repo.commit_all(worktree, "feat: a", "a.txt")
    fgraph(["complete", "T-0002", "--commit", sha], worktree, repo)
    landed = fgraph(["land", "S-0001", "--message", "feat: story"], planned, repo)
    started = fgraph(["start", "R-0002"], planned, repo)
    assert ("completed F-0001" in landed.out, started.status, started.err) == (True, 0, "")
