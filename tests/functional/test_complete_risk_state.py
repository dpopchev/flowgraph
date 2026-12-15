"""The answer of a Risk is checked after its state: a removed or a blocked Risk is refused by its
state, as a completed one is, whatever answer it is given.

Run end to end through `run` on the files of a record in a temporary directory, with the
development off; the landings run on the fake of the port of git (see risk_setup.py).
"""

from pathlib import Path

import pytest

from tests.functional.command import fgraph, runs
from tests.functional.fake_git import FakeGit, read_tree
from tests.functional.risk_setup import BRANCH, begin, finish, last, plan, worktree_of
from tests.functional.risk_setup import fgraph as on_fake

pytestmark = pytest.mark.functional

RISK = ("add", "risk", "The cache goes stale", "--trigger", "a stale read", "--impact", "wrong")
TASK = ("add", "task", "Write the guard", "--parent", "R-0001", "--output", "a guard file")
START = ("start", "R-0001")
START_TASK = ("start", "T-0001")
BLOCK = ("block", "R-0001", "--reason", "waiting", "--waiting-on", "the review")
REMOVE = ("remove", "R-0001", "--reason", "not needed")
MITIGATED = ("complete", "R-0001", "--decision", "d", "--answer", "mitigated")
OCCURRED = ("complete", "R-0001", "--decision", "d", "--answer", "occurred")
ACCEPTED = ("complete", "R-0001", "--decision", "d", "--answer", "accepted")


def refused(argv: tuple[str, ...], tmp_path: Path) -> tuple[int, str, str]:
    """The exit status of a run, its output and the last line of its error output."""
    outcome = fgraph(argv, tmp_path)
    return outcome.status, outcome.out, outcome.err.splitlines()[-1]


@pytest.mark.parametrize(
    "answer", [MITIGATED, OCCURRED, ACCEPTED], ids=["mitigated", "occurred", "accepted"]
)
def test_a_removed_risk_given_any_answer_is_refused_as_removed(
    answer: tuple[str, ...], tmp_path: Path
) -> None:
    runs(tmp_path, RISK, REMOVE)
    said = "fgraph: error: R-0001 is removed already"
    assert refused(answer, tmp_path) == (2, "", said)


@pytest.mark.parametrize("answer", [MITIGATED, OCCURRED], ids=["mitigated", "occurred"])
def test_a_blocked_risk_given_a_mitigating_or_occurred_answer_is_refused_as_blocked(
    answer: tuple[str, ...], tmp_path: Path
) -> None:
    runs(tmp_path, RISK, TASK, START, START_TASK, BLOCK)
    said = "fgraph: error: R-0001 is blocked: unblock it first"
    assert refused(answer, tmp_path) == (2, "", said)


def test_a_completed_risk_given_mitigated_is_refused_as_completed(tmp_path: Path) -> None:
    runs(tmp_path, RISK, ACCEPTED)
    assert refused(MITIGATED, tmp_path) == (2, "", "fgraph: error: R-0001 is completed already")


@pytest.fixture
def repo(tmp_path: Path) -> FakeGit:
    """The repository of the test, its checkout of main at project."""
    return FakeGit(tmp_path / "project")


@pytest.fixture
def planned(repo: FakeGit) -> Path:
    """The checkout of main, the development on, a Risk of complexity low with one Task."""
    return plan(repo)


@pytest.fixture
def ready(planned: Path, repo: FakeGit) -> Path:
    """The checkout of main, R-0001 started, every Task of it completed on its branch."""
    return finish(begin(planned, repo), repo)


@pytest.mark.parametrize("answer", ["mitigated", "accepted"])
def test_a_landing_of_a_blocked_risk_is_refused_with_main_and_the_branch_where_they_were(
    answer: str, ready: Path, repo: FakeGit
) -> None:
    on_fake(BLOCK, worktree_of(ready), repo)
    before, branch = repo.heads["main"], repo.heads[BRANCH]
    landed = on_fake(
        ["land", "R-0001", "--answer", answer, "--decision", "keyed", "--message", "feat: x"],
        ready,
        repo,
    )
    assert (landed.status, last(landed), repo.heads["main"], repo.heads[BRANCH]) == (
        2,
        "fgraph: error: R-0001 is blocked: unblock it first",
        before,
        branch,
    )


def test_a_landing_of_a_removed_risk_given_accepted_is_refused_with_main_where_it_was(
    planned: Path, repo: FakeGit
) -> None:
    on_fake(["start", "R-0001"], planned, repo)
    on_fake(REMOVE, planned, repo)
    before = repo.heads["main"]
    landed = on_fake(
        ["land", "R-0001", "--answer", "accepted", "--decision", "keyed", "--message", "feat: x"],
        planned,
        repo,
    )
    assert (landed.status, last(landed), repo.heads["main"]) == (
        2,
        "fgraph: error: R-0001 has no branch wi/R-0001-* to land",
        before,
    )


def test_a_remove_of_a_started_risk_in_its_worktree_is_refused_with_main_where_it_is(
    planned: Path, repo: FakeGit
) -> None:
    begin(planned, repo)
    removed = on_fake(REMOVE, worktree_of(planned), repo)
    checkout, worktree = planned, worktree_of(planned)
    assert (removed.status, last(removed)) == (
        2,
        f"fgraph: error: R-0001 is removed on main, in {checkout}: {worktree} is on {BRANCH}",
    )


def test_a_refused_remove_of_a_started_risk_in_its_worktree_writes_no_file_in_either_tree(
    planned: Path, repo: FakeGit
) -> None:
    begin(planned, repo)
    worktree = worktree_of(planned)
    held = (read_tree(planned / ".fgraph"), read_tree(worktree / ".fgraph"))
    on_fake(REMOVE, worktree, repo)
    now = (read_tree(planned / ".fgraph"), read_tree(worktree / ".fgraph"))
    assert now == held
