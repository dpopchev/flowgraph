"""B-0260: an amend of what a started work item realizes takes effect, or is refused; never both.

The steps of the Bug on the fake of the port of git, tests/functional/fake_git.py: a Feature of
three criteria, a Story under it realizing the third, started on its worktree branch, with the
development on. A started work item is amended in its worktree with its deviation.
"""

from collections.abc import Sequence
from pathlib import Path

import pytest

from tests.functional.command import Outcome, fgraph_on_fake
from tests.functional.fake_git import FakeGit

pytestmark = pytest.mark.functional

CRITERIA = ("--criterion", "a sent", "--criterion", "a receipt", "--criterion", "a late fee")
ADD_FEATURE = ["add", "feature", "Invoices are paid", *CRITERIA]
ADD_STORY = [
    *("add", "story", "Receipts print", "--given", "a paid invoice"),
    *("--when", "the user prints it", "--then", "a receipt prints"),
    *("--parent", "F-0001", "--realizes", "3"),
]
ADD_TASK = [
    *("add", "task", "Print it", "--parent", "S-0001", "--output", "a receipt"),
    *("--check", "make test"),
]
LEAF = "S-0001-receipts-print"
REALIZES = "  realizes     {}\n"
POINTED = "  realizes     2  a receipt\n"
LATE_FEE = "  realizes     3  a late fee\n"
DROP_THIRD = ["amend", "F-0001", "--criterion", "a sent", "--criterion", "a receipt"]


def amend(*given: str) -> list[str]:
    """The amend of S-0001 with these parts and its deviation."""
    return ["amend", "S-0001", *given, "--deviation", "the criterion is moved"]


@pytest.fixture
def repo(tmp_path: Path) -> FakeGit:
    """The repository of the test, its checkout of main at tmp_path / "project"."""
    return FakeGit(tmp_path / "project")


@pytest.fixture
def checkout(repo: FakeGit) -> Path:
    """The checkout of main with the development on and S-0001 started in its worktree."""
    path = repo.checkout
    (path / ".fgraph").mkdir()
    (path / ".fgraph" / "config.toml").write_text(
        "[development]\nenabled = true\n", encoding="utf-8"
    )
    repo.commit_all(path, "chore: turn the development on")
    for argv in (ADD_FEATURE, ADD_STORY, ADD_TASK, ["start", "F-0001"]):
        fgraph_on_fake(argv, path, repo)
    return path


@pytest.fixture
def worktree(checkout: Path, tmp_path: Path) -> Path:
    """The worktree of the started Story."""
    return tmp_path / "project.worktrees" / LEAF


def shown(cwd: Path, repo: FakeGit) -> str:
    """The realizes line of `fgraph show S-0001` in cwd, empty when it has none."""
    out = fgraph_on_fake(["show", "S-0001"], cwd, repo).out
    return "".join(line + "\n" for line in out.splitlines() if line.startswith("  realizes"))


def run(argv: Sequence[str], cwd: Path, repo: FakeGit) -> Outcome:
    """The run of the command in cwd."""
    return fgraph_on_fake(argv, cwd, repo)


def test_the_story_realizes_the_third_criterion_once_started(worktree: Path, repo: FakeGit) -> None:
    assert shown(worktree, repo) == LATE_FEE


def test_an_amend_to_the_second_criterion_is_either_taken_or_refused_never_unchanged(
    worktree: Path, repo: FakeGit
) -> None:
    outcome = run(amend("--realizes", "2"), worktree, repo)
    assert (outcome.status, shown(worktree, repo)) in {(0, POINTED), (2, LATE_FEE)}


def test_an_amend_to_the_second_criterion_that_prints_amended_has_moved_the_story(
    worktree: Path, repo: FakeGit
) -> None:
    outcome = run(amend("--realizes", "2"), worktree, repo)
    assert ("amended S-0001\n" in outcome.out) == (shown(worktree, repo) == POINTED)


def test_an_amend_of_realizes_to_none_that_prints_amended_has_taken_it_away(
    worktree: Path, repo: FakeGit
) -> None:
    outcome = run(amend("--realizes", "none"), worktree, repo)
    assert ("amended S-0001\n" in outcome.out) == (shown(worktree, repo) == "")


def test_an_amend_of_realizes_past_the_criteria_is_refused_naming_the_feature(
    worktree: Path, repo: FakeGit
) -> None:
    outcome = run(amend("--realizes", "9"), worktree, repo)
    assert (outcome.status, outcome.err.splitlines()[-1:], shown(worktree, repo)) == (
        2,
        ["fgraph: error: F-0001 has no criterion 9: its criteria count from 1 to 3"],
        LATE_FEE,
    )


def test_the_criterion_a_story_was_pointed_away_from_is_then_taken_off_its_feature(
    checkout: Path, worktree: Path, repo: FakeGit
) -> None:
    refused = run([*DROP_THIRD, "--deviation", "the late fee goes"], checkout, repo)
    run(amend("--realizes", "2"), worktree, repo)
    taken = run([*DROP_THIRD, "--deviation", "the late fee goes"], checkout, repo)
    assert (refused.status, taken.status) == (2, 0)
