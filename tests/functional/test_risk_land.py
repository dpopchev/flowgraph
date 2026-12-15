"""The criterion of S-0320, its landing: a Risk lands as mitigated and what follows takes it.

Run end to end through `run` on the fake of the port of git (see tests/functional/risk_setup.py).
Each test that fails on main is marked pytest.mark.xfail(strict=True) by the step of S-0320 that
makes it pass, and that step takes the mark off.
"""

from pathlib import Path

import pytest

from tests.functional.fake_git import FakeGit
from tests.functional.risk_setup import (
    BRANCH,
    LAND,
    begin,
    fgraph,
    finish,
    last,
    plan,
    worktree_of,
)

pytestmark = pytest.mark.functional

WORKS = pytest.mark.xfail(strict=True, reason="S-0320: the commands of a started Risk take it")
LANDS = pytest.mark.xfail(strict=True, reason="S-0320: land takes a Risk, answer mitigated")
AFTER = pytest.mark.xfail(strict=True, reason="S-0320: a landed Risk is taken by what follows")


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


@pytest.fixture
def ready(started: Path, repo: FakeGit) -> Path:
    """The checkout of main, every Task of the started R-0001 completed on its branch."""
    return finish(started, repo)


@WORKS
def test_a_started_risk_is_blocked_and_unblocked_in_its_worktree(
    started: Path, repo: FakeGit
) -> None:
    worktree = worktree_of(started)
    blocked = fgraph(["block", "R-0001", "--reason", "r", "--waiting-on", "x"], worktree, repo)
    unblocked = fgraph(["unblock", "R-0001"], worktree, repo)
    assert (blocked.out, unblocked.out) == ("blocked R-0001\n", "unblocked R-0001\n")


@WORKS
def test_a_started_risk_is_handed_and_noted_in_its_worktree(started: Path, repo: FakeGit) -> None:
    worktree = worktree_of(started)
    handed = fgraph(["hand", "R-0001", "--agent", "a1"], worktree, repo)
    noted = fgraph(["note", "R-0001", "--progress", "a step"], worktree, repo)
    assert (handed.out, noted.out) == ("handed R-0001 to a1\n", "noted R-0001\n")


@LANDS
def test_the_landing_completes_it_as_mitigated_and_prints_no_run_line(
    ready: Path, repo: FakeGit
) -> None:
    landed = fgraph(LAND, ready, repo)
    merge = repo.at("main^").sha[:7]
    shown = fgraph(["show", "R-0001"], ready, repo).out
    assert (landed.status, landed.out) == (0, f"landed R-0001 at {merge}\n")
    assert all(
        text in shown for text in ("answer       mitigated", "keyed (answer mitigated)", merge)
    )
    assert [name for name in repo.heads if name.startswith("wi/")] == []


@LANDS
@pytest.mark.parametrize(
    ("given", "said"),
    [
        ([], "R-0001 lands with the answer mitigated alone, not no answer"),
        (["--decision", "d"], "R-0001 lands with the answer mitigated alone, not no answer"),
        (
            ["--answer", "resolved", "--decision", "d"],
            "R-0001 lands with the answer mitigated alone, not the answer resolved",
        ),
        (
            ["--answer", "occurred", "--decision", "d"],
            "R-0001 lands with the answer mitigated alone, not the answer occurred",
        ),
    ],
    ids=["no-answer", "decision-alone", "resolved", "occurred"],
)
def test_a_landing_with_no_answer_or_another_than_mitigated_is_refused_with_main_where_it_was(
    given: list[str], said: str, ready: Path, repo: FakeGit
) -> None:
    before = repo.heads["main"]
    refused = fgraph(["land", "R-0001", "--message", "feat: x", *given], ready, repo)
    assert (refused.status, last(refused), repo.heads["main"], BRANCH in repo.heads) == (
        2,
        f"fgraph: error: {said}",
        before,
        True,
    )


@LANDS
def test_a_landing_with_an_open_task_is_refused_with_main_where_it_was(
    started: Path, repo: FakeGit
) -> None:
    before = repo.heads["main"]
    refused = fgraph(LAND, started, repo)
    assert (refused.status, last(refused), repo.heads["main"]) == (
        2,
        "fgraph: error: R-0001 has Tasks to complete first: T-0001",
        before,
    )


@LANDS
def test_landing_with_every_task_removed_is_refused_with_main_and_the_branch_where_they_were(
    planned: Path, repo: FakeGit
) -> None:
    fgraph(["start", "R-0001"], planned, repo)
    worktree = worktree_of(planned)
    fgraph(["remove", "T-0001", "--reason", "not needed"], worktree, repo)
    before = repo.heads["main"]
    branch = repo.heads[BRANCH]
    refused = fgraph(LAND, planned, repo)
    assert (refused.status, last(refused), repo.heads["main"], repo.heads[BRANCH]) == (
        2,
        "fgraph: error: R-0001 has no completed Task: the answer mitigated needs one",
        before,
        branch,
    )


@AFTER
def test_verify_of_a_landed_risk_is_refused_and_release_counts_it_as_a_patch(
    ready: Path, repo: FakeGit
) -> None:
    fgraph(LAND, ready, repo)
    verified = fgraph(["verify", "R-0001", "--yes", "ran"], ready, repo)
    released = fgraph(["release"], ready, repo)
    assert (verified.status, last(verified)) == (
        2,
        "fgraph: error: R-0001 is a Risk: fgraph verify takes a completed Story, Bug or Upkeep",
    )
    assert (released.status, released.out) == (
        0,
        "next v0.1.0 (patch: R-0001 is a Risk); tag with --yes, --patch, --minor or --version\n",
    )


@AFTER
def test_show_of_a_landed_risk_has_its_done_block_with_no_answer_asked(
    ready: Path, repo: FakeGit
) -> None:
    fgraph(LAND, ready, repo)
    shown = fgraph(["show", "R-0001"], ready, repo).out
    assert "  record     yes  1 completed, 0 open, verified none\n" in shown
