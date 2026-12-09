"""The criterion of B-0053: a file under a directory a Task puts out of bounds is not named by it.

Run end to end through `run` on the fake of the port of git, tests/functional/fake_git.py; no git
process is started (F-0047#1). A text of a Task is read up to the words `Out of bounds:`, so a directory named after them names no
file, while the same directory named before them still names every file under it.
"""

from collections.abc import Sequence
from datetime import UTC, datetime
from pathlib import Path
from typing import Unpack

import pytest

from flowgraph.cli import run_gate
from tests.functional.command import Effects, Outcome, fgraph_on_fake
from tests.functional.fake_git import FakeGit

pytestmark = pytest.mark.functional

GATED: Effects = {"run_gate": run_gate, "run_check": run_gate}

NOW = datetime(2026, 1, 1, tzinfo=UTC)
CRITERION = ("--given", "a state", "--when", "an action", "--then", "another")
TITLE = "Raise the Stories fgraph lists from 0 to 1"
ADD_STORY = ["add", "story", TITLE, *CRITERION]
WORKTREE = Path("project.worktrees") / "S-0001-raise-the-stories-fgraph"
BRANCH = "wi/S-0001-raise-the-stories-fgraph"
ON = "[development]\nenabled = true\n"
MESSAGE = ("--message", "feat: change")
LINE = (
    "fgraph: error: T-0001 cannot complete: the commit {sha} changed what its brief does not "
    "name: {files}"
)
COMMIT_LINE = (
    "fgraph: error: T-0001 cannot commit: its brief does not name src/other.py -- "
    "nothing is committed; take each back or have the brief name it"
)
DIRECTORY = "src/"
OUTSIDE = "Change src/named.py alone. Out of bounds: every file under " + DIRECTORY


def fgraph(argv: Sequence[str], cwd: Path, repo: FakeGit, **effects: Unpack[Effects]) -> Outcome:
    """Run the command in cwd on the repository of the test, given those effects."""
    return fgraph_on_fake(argv, cwd, repo, **effects)


def add_task(output: str, title: str, description: str, check: str) -> list[str]:
    """The argv that adds T-0001 under S-0001, its description only when it is not blank."""
    argv = ["add", "task", title, "--parent", "S-0001", "--output", output]
    if check:
        argv += ["--check", check]
    return [*argv, "--description", description] if description.strip() else argv


def started_task(
    repo: FakeGit,
    output: str,
    *,
    title: str = "a title",
    description: str = "",
    check: str = "true",
) -> Path:
    """The worktree of a started Story that holds T-0001, started, with the texts given."""
    checkout = repo.checkout
    record = checkout / ".fgraph"
    record.mkdir(parents=True)
    (record / "config.toml").write_text(ON, encoding="utf-8")
    repo.commit_all(checkout, "chore: turn the development on")
    task = add_task(output, title, description, check)
    for argv in (ADD_STORY, task, ["start", "S-0001"]):
        fgraph(argv, checkout, repo, **GATED)
    worktree = checkout.parent / WORKTREE
    fgraph(["start", "T-0001"], worktree, repo, **GATED)
    return worktree


def changed(where: Path, *names: str) -> None:
    """Write each file with a change and a newline, its parents made; commit nothing."""
    for name in names:
        (where / name).parent.mkdir(parents=True, exist_ok=True)
        (where / name).write_text("a change\n", encoding="utf-8")


def committed(repo: FakeGit, where: Path, *names: str) -> str:
    """Write each file in where, commit them together and give the sha of that commit."""
    changed(where, *names)
    return repo.commit_all(where, "feat: change the files", *names)


def complete(where: Path, repo: FakeGit, sha: str, item: str = "T-0001") -> Outcome:
    """Complete the item in where at the commit given."""
    return fgraph(["complete", item, "--commit", sha], where, repo, **GATED)


def commit(where: Path, repo: FakeGit, *argv: str) -> Outcome:
    """The outcome of fgraph commit T-0001 with the arguments, run in where."""
    return fgraph(["commit", "T-0001", *argv], where, repo, **GATED)


def not_named(cwd: Path, repo: FakeGit, *argv: str) -> Outcome:
    """The outcome of fgraph brief S-0001 --not-named with the arguments, run in cwd."""
    return fgraph(["brief", "S-0001", "--not-named", *argv], cwd, repo, **GATED)


def last_line(refused: Outcome) -> list[str]:
    """The last line of the error output of a run, as a list of at most one."""
    return refused.err.splitlines()[-1:]


@pytest.fixture
def repo(tmp_path: Path) -> FakeGit:
    """The repository of the test, its checkout of main at tmp_path / "project"."""
    return FakeGit(tmp_path / "project")


class TestAFileUnderADirectoryPutOutOfBounds:
    @pytest.fixture
    def worktree(self, repo: FakeGit) -> Path:
        return started_task(repo, "changed: src/named.py", description=OUTSIDE)

    def test_complete_is_refused_naming_the_file_under_the_directory(
        self, worktree: Path, repo: FakeGit
    ) -> None:
        sha = committed(repo, worktree, "src/named.py", "src/other.py")
        refused = complete(worktree, repo, sha)
        assert (refused.status, last_line(refused)) == (
            2,
            [LINE.format(sha=sha, files="src/other.py")],
        )

    def test_commit_is_refused_naming_the_file_under_the_directory(
        self, worktree: Path, repo: FakeGit
    ) -> None:
        changed(worktree, "src/named.py", "src/other.py")
        refused = commit(worktree, repo, *MESSAGE)
        assert (refused.status, last_line(refused)) == (2, [COMMIT_LINE])

    def test_brief_not_named_lists_the_file_under_the_directory(
        self, worktree: Path, repo: FakeGit
    ) -> None:
        changed(worktree, "src/named.py", "src/other.py")
        assert not_named(worktree, repo).out == "src/other.py\n"


def test_a_directory_named_before_the_words_still_names_its_files(repo: FakeGit) -> None:
    description = "Change every file under src/flowgraph/. Out of bounds: docs/notes.md"
    worktree = started_task(repo, "an output", description=description)
    sha = committed(repo, worktree, "src/flowgraph/other.py")
    assert complete(worktree, repo, sha).status == 0
