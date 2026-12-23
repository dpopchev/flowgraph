"""The criterion of B-0264 for a started work item: its way out ends at the place after a sync.

Run end to end on the fake of the port of git, tests/functional/fake_git.py. The amend of the
Feature takes the criterion of S-0001 away and is refused with the way out of a started work
item; the way out followed, the place is taken once the worktree is synced.
"""

from collections.abc import Sequence
from pathlib import Path

import pytest

from tests.functional.command import Outcome, fgraph_on_fake
from tests.functional.fake_git import FakeGit

pytestmark = pytest.mark.functional

ADD_FEATURE = [
    "add", "feature", "A seller is paid", "--criterion", "A seller sends an invoice",
    "--criterion", "A seller gets the money",
]  # fmt: skip
ADD_STORY = [
    "add", "story", "Invoice is sent", "--given", "a delivered order", "--when",
    "the seller sends the invoice", "--then", "the invoice is sent", "--parent", "F-0001",
    "--realizes", "1",
]  # fmt: skip
ADD_TASK = [
    "add", "task", "Send it", "--parent", "S-0001", "--output", "an invoice", "--check", "x",
]  # fmt: skip
TAKE_FIRST = [
    "amend", "F-0001", "--criterion", "A seller gets the money", "--deviation", "take 1 away",
]  # fmt: skip
UNPOINT = ["amend", "S-0001", "--realizes", "none", "--deviation", "unpointed"]
POINT = ["amend", "S-0001", "--realizes", "1", "--deviation", "pointed"]
WORKTREE = Path("project.worktrees") / "S-0001-invoice-is-sent"
LINE = (
    "fgraph: error: F-0001 cannot change its criteria: S-0001 is started for criterion 1, A "
    "seller sends an invoice -- that text is taken away and another takes its place; point it "
    "at none first with its deviation, then, after fgraph sync in its worktree, at another "
    "criterion"
)


def fgraph(argv: Sequence[str], cwd: Path, repo: FakeGit) -> Outcome:
    """Run the command in cwd on the repository of the test."""
    return fgraph_on_fake(argv, cwd, repo)


@pytest.fixture
def repo(tmp_path: Path) -> FakeGit:
    """A repository whose S-0001 is started on place 1 of F-0001."""
    repo = FakeGit(tmp_path / "project")
    record = repo.checkout / ".fgraph"
    record.mkdir()
    (record / "config.toml").write_text("[development]\nenabled = true\n", encoding="utf-8")
    repo.commit_all(repo.checkout, "chore: turn the development on")
    for argv in (ADD_FEATURE, ADD_STORY, ADD_TASK, ["start", "F-0001"]):
        fgraph(argv, repo.checkout, repo)
    fgraph(["start", "T-0001"], tmp_path / WORKTREE, repo)
    return repo


def test_the_amend_that_takes_the_criterion_away_is_refused_with_the_way_out_of_a_started_one(
    repo: FakeGit,
) -> None:
    refused = fgraph(TAKE_FIRST, repo.checkout, repo)
    assert (refused.status, refused.err.splitlines()[-1:]) == (2, [LINE])


def test_the_refused_amend_leaves_the_work_item_on_its_criterion(repo: FakeGit) -> None:
    fgraph(TAKE_FIRST, repo.checkout, repo)
    shown = fgraph(["show", "S-0001"], repo.checkout, repo).out
    assert "realizes     1  A seller sends an invoice\n" in shown


def test_the_way_out_ends_on_the_new_text_once_the_worktree_is_synced(
    repo: FakeGit, tmp_path: Path
) -> None:
    worktree = tmp_path / WORKTREE
    fgraph(UNPOINT, worktree, repo)
    fgraph(TAKE_FIRST, repo.checkout, repo)
    fgraph(["sync"], worktree, repo)
    pointed = fgraph(POINT, worktree, repo)
    shown = fgraph(["show", "S-0001"], repo.checkout, repo).out
    assert (pointed.status, "realizes     1  A seller gets the money\n" in shown) == (0, True)
