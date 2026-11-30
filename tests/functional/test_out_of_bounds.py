"""The criterion of B-0053: a file under a directory a Task puts out of bounds is not named by it.

Run end to end through `run` on a real git repository in a temporary directory, never a faked
git; the identity of its commits comes from the environment and no git config is read. A text
of a Task is read up to the words `Out of bounds:`, so a directory named after them names no
file, while the same directory named before them still names every file under it.
"""

import subprocess
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

import pytest

from flowgraph.cli import open_files, open_git, read_config, run, run_gate

pytestmark = pytest.mark.functional

NOW = datetime(2026, 1, 1, tzinfo=UTC)
CRITERION = ("--given", "a state", "--when", "an action", "--then", "another")
TITLE = "Raise the Stories fgraph lists from 0 to 1"
ADD_STORY = ["add", "story", TITLE, *CRITERION]
WORKTREE = Path("project.worktrees") / "S-0001-raise-the-stories-fgraph"
BRANCH = "wi/S-0001-raise-the-stories-fgraph"
ON = "[development]\nenabled = true\n"
IDENTITY = {
    "GIT_AUTHOR_NAME": "a developer",
    "GIT_AUTHOR_EMAIL": "developer@example.com",
    "GIT_COMMITTER_NAME": "a developer",
    "GIT_COMMITTER_EMAIL": "developer@example.com",
}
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
XFAIL = pytest.mark.xfail(
    strict=True, reason="B-0053: a directory put out of bounds names every file under it"
)


@dataclass(frozen=True)
class Outcome:
    """What one run of the command left: its exit status, its output and its error output."""

    status: int
    out: str
    err: str


def fgraph(argv: Sequence[str], cwd: Path) -> Outcome:
    """Run the command in cwd, whose record is `.fgraph/`, on its files and the real git."""
    (cwd / ".fgraph").mkdir(exist_ok=True)
    out: list[str] = []
    err: list[str] = []
    status = run(
        argv,
        cwd,
        Path.is_dir,
        out.append,
        err.append,
        open_store=open_files,
        now=lambda: NOW,
        open_git=open_git,
        load_config=read_config,
        run_gate=run_gate,
        run_check=run_gate,
    )
    return Outcome(status, "".join(out), "".join(err))


def git(cwd: Path, *args: str) -> str:
    """The output of the git command run in cwd, stripped; fails the test on a non-zero exit."""
    done = subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True, text=True)
    return done.stdout.strip()


def add_task(output: str, title: str, description: str, check: str) -> list[str]:
    """The argv that adds T-0001 under S-0001, its description only when it is not blank."""
    argv = ["add", "task", title, "--parent", "S-0001", "--output", output]
    if check:
        argv += ["--check", check]
    return [*argv, "--description", description] if description.strip() else argv


def started_task(
    tmp_path: Path,
    output: str,
    *,
    title: str = "a title",
    description: str = "",
    check: str = "true",
) -> Path:
    """The worktree of a started Story that holds T-0001, started, with the texts given."""
    checkout = tmp_path / "project"
    record = checkout / ".fgraph"
    record.mkdir(parents=True)
    git(checkout, "init", "--quiet", "--initial-branch", "main")
    (record / "config.toml").write_text(ON, encoding="utf-8")
    git(checkout, "add", ".fgraph/config.toml")
    git(checkout, "commit", "--quiet", "--message", "chore: turn the development on")
    task = add_task(output, title, description, check)
    for argv in (ADD_STORY, task, ["start", "S-0001"]):
        fgraph(argv, checkout)
    worktree = tmp_path / WORKTREE
    fgraph(["start", "T-0001"], worktree)
    return worktree


def changed(where: Path, *names: str) -> None:
    """Write each file with a change and a newline, its parents made; commit nothing."""
    for name in names:
        (where / name).parent.mkdir(parents=True, exist_ok=True)
        (where / name).write_text("a change\n", encoding="utf-8")


def committed(where: Path, *names: str) -> str:
    """Write each file in where, commit them together and give the sha of that commit."""
    changed(where, *names)
    for name in names:
        git(where, "add", name)
    git(where, "commit", "--quiet", "--message", "feat: change the files")
    return git(where, "rev-parse", "HEAD")


def complete(where: Path, sha: str, item: str = "T-0001") -> Outcome:
    """Complete the item in where at the commit given."""
    return fgraph(["complete", item, "--commit", sha], where)


def commit(where: Path, *argv: str) -> Outcome:
    """The outcome of fgraph commit T-0001 with the arguments, run in where."""
    return fgraph(["commit", "T-0001", *argv], where)


def not_named(cwd: Path, *argv: str) -> Outcome:
    """The outcome of fgraph brief S-0001 --not-named with the arguments, run in cwd."""
    return fgraph(["brief", "S-0001", "--not-named", *argv], cwd)


def last_line(refused: Outcome) -> list[str]:
    """The last line of the error output of a run, as a list of at most one."""
    return refused.err.splitlines()[-1:]


@pytest.fixture(autouse=True)
def environment(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """The identity of every commit from the environment, and no git config of the machine."""
    for name, value in IDENTITY.items():
        monkeypatch.setenv(name, value)
    empty = tmp_path / "gitconfig"
    empty.touch()
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", str(empty))
    monkeypatch.setenv("GIT_CONFIG_NOSYSTEM", "1")


class TestAFileUnderADirectoryPutOutOfBounds:
    @pytest.fixture
    def worktree(self, tmp_path: Path) -> Path:
        return started_task(tmp_path, "changed: src/named.py", description=OUTSIDE)

    @XFAIL
    def test_complete_is_refused_naming_the_file_under_the_directory(self, worktree: Path) -> None:
        sha = committed(worktree, "src/named.py", "src/other.py")
        refused = complete(worktree, sha)
        assert (refused.status, last_line(refused)) == (
            2,
            [LINE.format(sha=sha, files="src/other.py")],
        )

    @XFAIL
    def test_commit_is_refused_naming_the_file_under_the_directory(self, worktree: Path) -> None:
        changed(worktree, "src/named.py", "src/other.py")
        refused = commit(worktree, *MESSAGE)
        assert (refused.status, last_line(refused)) == (2, [COMMIT_LINE])

    @XFAIL
    def test_brief_not_named_lists_the_file_under_the_directory(self, worktree: Path) -> None:
        changed(worktree, "src/named.py", "src/other.py")
        assert not_named(worktree).out == "src/other.py\n"


def test_a_directory_named_before_the_words_still_names_its_files(tmp_path: Path) -> None:
    description = "Change every file under " + DIRECTORY + ". Out of bounds: docs/notes.md"
    worktree = started_task(tmp_path, "an output", description=description)
    sha = committed(worktree, "src/other.py")
    assert complete(worktree, sha).status == 0
