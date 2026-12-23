"""The criterion of B-0263: a started work item is pointed at a place against the criteria of main.

Run end to end on the fake of the port of git, tests/functional/fake_git.py. The Feature is
amended on main after the work item started, so its copy in the worktree is behind main until
fgraph sync: the amend of a place there is refused, exit 2, with nothing written; none is let by,
and the place is taken once the worktree is synced.
"""

from collections.abc import Sequence
from pathlib import Path

import pytest

from tests.functional.command import Outcome, fgraph_on_fake
from tests.functional.fake_git import FakeGit

pytestmark = pytest.mark.functional

CRITERION = ("--given", "a paid invoice", "--when", "the user prints it", "--then", "it prints")
ADD_FEATURE = [
    "add", "feature", "Pay invoices", "--criterion", "A user sees invoices",
    "--criterion", "A user pays by card", "--criterion", "A user gets receipts",
]  # fmt: skip
ADD_STORY = ["add", "story", "Print receipts", *CRITERION, "--parent", "F-0001", "--realizes", "3"]
ADD_TASK = [
    "add",
    "task",
    "Print it",
    "--parent",
    "S-0001",
    "--output",
    "a receipt",
    "--check",
    "x",
]
DROP_FIRST = [
    "amend", "F-0001", "--criterion", "A user pays by card", "--criterion", "A user gets receipts",
    "--deviation", "drop 1",
]  # fmt: skip
POINT = ["amend", "S-0001", "--realizes", "2", "--deviation", "pointed"]
UNPOINT = ["amend", "S-0001", "--realizes", "none", "--deviation", "unpointed"]
WORKTREE = Path("project.worktrees") / "S-0001-print-receipts"
LINE = (
    "fgraph: error: S-0001 is started: the criteria of F-0001 in its worktree are behind main "
    "-- run fgraph sync in its worktree first"
)


def fgraph(argv: Sequence[str], cwd: Path, repo: FakeGit) -> Outcome:
    """Run the command in cwd on the repository of the test."""
    return fgraph_on_fake(argv, cwd, repo)


@pytest.fixture
def repo(tmp_path: Path) -> FakeGit:
    """A repository whose S-0001 is started on place 3, then F-0001 amended on main to drop 1."""
    repo = FakeGit(tmp_path / "project")
    record = repo.checkout / ".fgraph"
    record.mkdir()
    (record / "config.toml").write_text("[development]\nenabled = true\n", encoding="utf-8")
    repo.commit_all(repo.checkout, "chore: turn the development on")
    for argv in (ADD_FEATURE, ADD_STORY, ADD_TASK, ["start", "F-0001"]):
        fgraph(argv, repo.checkout, repo)
    fgraph(["start", "T-0001"], tmp_path / WORKTREE, repo)
    return repo


@pytest.fixture
def worktree(tmp_path: Path) -> Path:
    """The worktree of the branch of S-0001."""
    return tmp_path / WORKTREE


@pytest.fixture
def behind(repo: FakeGit, worktree: Path) -> Path:
    """The worktree once S-0001 is on none and F-0001 on main has dropped its first criterion."""
    fgraph(UNPOINT, worktree, repo)
    fgraph(DROP_FIRST, repo.checkout, repo)
    return worktree


def test_a_place_amended_in_a_worktree_behind_main_is_refused_naming_fgraph_sync(
    repo: FakeGit, behind: Path
) -> None:
    refused = fgraph(POINT, behind, repo)
    assert (refused.status, refused.err.splitlines()[-1:]) == (2, [LINE])


def test_the_refused_amend_leaves_the_work_item_on_none(repo: FakeGit, behind: Path) -> None:
    fgraph(POINT, behind, repo)
    assert "realizes" not in fgraph(["show", "S-0001"], behind, repo).out


def test_none_is_let_by_in_a_worktree_behind_main(repo: FakeGit, behind: Path) -> None:
    assert fgraph([*UNPOINT[:4], "--deviation", "again"], behind, repo).status == 0


def test_the_place_is_taken_once_the_worktree_is_synced(repo: FakeGit, behind: Path) -> None:
    fgraph(["sync"], behind, repo)
    amended = fgraph(POINT, behind, repo)
    assert (
        amended.status,
        "realizes     2  A user gets receipts\n"
        in fgraph(["show", "S-0001"], repo.checkout, repo).out,
    ) == (0, True)


def test_on_main_a_work_item_in_backlog_is_pointed_at_a_place_as_before(
    tmp_path: Path,
) -> None:
    repo = FakeGit(tmp_path / "project")
    for argv in (ADD_FEATURE, ADD_STORY):
        fgraph(argv, repo.checkout, repo)
    assert fgraph(["amend", "S-0001", "--realizes", "2"], repo.checkout, repo).status == 0
