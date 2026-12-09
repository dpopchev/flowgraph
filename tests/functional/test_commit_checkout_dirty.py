"""The criterion of B-0049: fgraph commit names a dirty path of the checkout of main by a warning.

Run end to end through `run` on the fake of the port of git, tests/functional/fake_git.py; no git
process is started (F-0047#1). The Task is started in the worktree of its Story, where its work is;
the checkout of main holds the changes that are not committed.
"""

from collections.abc import Sequence
from datetime import UTC, datetime
from pathlib import Path
from typing import Unpack

import pytest

from tests.functional.command import Effects, Outcome, fgraph_on_fake
from tests.functional.fake_git import FakeGit

pytestmark = pytest.mark.functional

UNCHECKED: Effects = {"run_check": lambda command, directory: 0}

NOW = datetime(2026, 1, 1, tzinfo=UTC)
CRITERION = ("--given", "a state", "--when", "an action", "--then", "another")
TITLE = "Raise the Stories fgraph lists from 0 to 1"
ADD_STORY = ["add", "story", TITLE, *CRITERION]
WORKTREE = Path("project.worktrees") / "S-0001-raise-the-stories-fgraph"
MESSAGE = ("--message", "feat: name the files")
ON = "[development]\nenabled = true\n"
NAMED = "changed: src/named.py"
WARNING = (
    "fgraph: warning: the checkout of main holds changes not committed: {files} "
    "-- the commit of T-0001 leaves them where they are\n"
)


def fgraph(argv: Sequence[str], cwd: Path, repo: FakeGit, **effects: Unpack[Effects]) -> Outcome:
    """Run the command in cwd on the repository of the test, given those effects."""
    return fgraph_on_fake(argv, cwd, repo, **effects)


@pytest.fixture
def repo(tmp_path: Path) -> FakeGit:
    """The repository of the test, its checkout of main at tmp_path / "project"."""
    return FakeGit(tmp_path / "project")


def started_task(
    repo: FakeGit,
    output: str,
    *,
    title: str = "a title",
    description: str = "",
    start_task: bool = True,
) -> Path:
    """The worktree of a started Story whose T-0001 has the three texts, started when asked."""
    checkout = repo.checkout
    record = checkout / ".fgraph"
    record.mkdir(parents=True)
    (record / "config.toml").write_text(ON, encoding="utf-8")
    repo.commit_all(checkout, "chore: turn the development on")
    add_task = ["add", "task", title, "--parent", "S-0001", "--output", output, "--check", "true"]
    if description.strip():
        add_task += ["--description", description]
    for argv in (ADD_STORY, add_task, ["start", "S-0001"]):
        fgraph(argv, checkout, repo)
    worktree = repo.checkout.parent / WORKTREE
    if start_task:
        fgraph(["start", "T-0001"], worktree, repo)
    return worktree


def changed(where: Path, *names: str) -> None:
    """Write each file with a change and a newline, its parents made; commit nothing."""
    for name in names:
        (where / name).parent.mkdir(parents=True, exist_ok=True)
        (where / name).write_text("a change\n", encoding="utf-8")


def commit(cwd: Path, repo: FakeGit, *argv: str) -> Outcome:
    """The outcome of fgraph commit T-0001 with the arguments, run in cwd."""
    return fgraph(["commit", "T-0001", *argv], cwd, repo, **UNCHECKED)


@pytest.fixture
def worktree(repo: FakeGit) -> Path:
    """The Task names src/named.py; other.txt is tracked on main and changed there, uncommitted."""
    worktree = started_task(repo, NAMED)
    checkout = repo.checkout
    (checkout / "other.txt").write_text("committed\n", encoding="utf-8")
    repo.commit_all(checkout, "chore: add other", "other.txt")
    changed(checkout, "other.txt")
    changed(worktree, "src/named.py")
    return worktree


class TestTheDirtyCheckoutOfMain:
    def test_a_tracked_file_changed_there_is_named_by_one_warning(
        self, worktree: Path, repo: FakeGit
    ) -> None:
        outcome = commit(worktree, repo, *MESSAGE)
        assert (outcome.status, outcome.err) == (0, WARNING.format(files="other.txt"))

    def test_untracked_and_tracked_files_are_named_in_order(
        self, worktree: Path, repo: FakeGit
    ) -> None:
        changed(repo.checkout, "new.txt")
        outcome = commit(worktree, repo, *MESSAGE)
        assert (outcome.status, outcome.err) == (0, WARNING.format(files="new.txt, other.txt"))

    def test_it_exits_0_and_says_the_sha_of_the_commit(self, worktree: Path, repo: FakeGit) -> None:
        outcome = commit(worktree, repo, *MESSAGE)
        sha = repo.head(worktree).sha
        assert (outcome.status, outcome.out) == (0, f"committed T-0001 of S-0001 at {sha}\n")

    def test_the_commit_holds_the_named_file_alone(self, worktree: Path, repo: FakeGit) -> None:
        commit(worktree, repo, *MESSAGE)
        assert repo.changed_files(repo.head(worktree).sha) == ["src/named.py"]

    def test_other_txt_stays_as_it_was_changed(self, worktree: Path, repo: FakeGit) -> None:
        commit(worktree, repo, *MESSAGE)
        assert repo.uncommitted(repo.checkout) == ["other.txt"]

    def test_a_clean_checkout_says_nothing(self, repo: FakeGit) -> None:
        worktree = started_task(repo, NAMED)
        changed(worktree, "src/named.py")
        assert commit(worktree, repo, *MESSAGE).err == ""

    def test_a_path_git_ignores_there_says_nothing(self, repo: FakeGit) -> None:
        worktree = started_task(repo, NAMED)
        checkout = repo.checkout
        (checkout / ".gitignore").write_text("local/\n", encoding="utf-8")
        repo.ignore("local/")
        repo.commit_all(checkout, "chore: ignore local", ".gitignore")
        changed(checkout, "local/notes.txt")
        changed(worktree, "src/named.py")
        assert commit(worktree, repo, *MESSAGE).err == ""
