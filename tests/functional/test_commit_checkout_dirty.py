"""The criterion of B-0049: fgraph commit names a dirty path of the checkout of main by a warning.

Run end to end through `run` on a real git repository in a temporary directory, never a faked
git; the identity of its commits comes from the environment and no git config is read. The
Task is started in the worktree of its Story, where its work is; the checkout of main holds the
changes that are not committed.
"""

import subprocess
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

import pytest

from flowgraph.cli import open_files, open_git, read_config, run

pytestmark = pytest.mark.functional

NOW = datetime(2026, 1, 1, tzinfo=UTC)
CRITERION = ("--given", "a state", "--when", "an action", "--then", "another")
TITLE = "Raise the Stories fgraph lists from 0 to 1"
ADD_STORY = ["add", "story", TITLE, *CRITERION]
WORKTREE = Path("project.worktrees") / "S-0001-raise-the-stories-fgraph"
MESSAGE = ("--message", "feat: name the files")
ON = "[development]\nenabled = true\n"
IDENTITY = {
    "GIT_AUTHOR_NAME": "a developer",
    "GIT_AUTHOR_EMAIL": "developer@example.com",
    "GIT_COMMITTER_NAME": "a developer",
    "GIT_COMMITTER_EMAIL": "developer@example.com",
}
NAMED = "changed: src/named.py"
WARNING = (
    "fgraph: warning: the checkout of main holds changes not committed: {files} "
    "-- the commit of T-0001 leaves them where they are\n"
)
XFAIL = pytest.mark.xfail(
    strict=True, reason="B-0049: fgraph commit says nothing of a dirty file of the checkout of main"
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
    try:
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
        )
    except SystemExit as refused:  # argparse refuses an option it does not know, before the run
        status = int(str(refused.code))
    return Outcome(status, "".join(out), "".join(err))


def git(cwd: Path, *args: str) -> str:
    """The output of the git command run in cwd, stripped; fails the test on a non-zero exit."""
    done = subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True, text=True)
    return done.stdout.strip()


def started_task(
    tmp_path: Path,
    output: str,
    *,
    title: str = "a title",
    description: str = "",
    start_task: bool = True,
) -> Path:
    """The worktree of a started Story whose T-0001 has the three texts, started when asked."""
    checkout = tmp_path / "project"
    record = checkout / ".fgraph"
    record.mkdir(parents=True)
    git(checkout, "init", "--quiet", "--initial-branch", "main")
    (record / "config.toml").write_text(ON, encoding="utf-8")
    git(checkout, "add", ".fgraph/config.toml")
    git(checkout, "commit", "--quiet", "--message", "chore: turn the development on")
    add_task = ["add", "task", title, "--parent", "S-0001", "--output", output, "--check", "true"]
    if description.strip():
        add_task += ["--description", description]
    for argv in (ADD_STORY, add_task, ["start", "S-0001"]):
        fgraph(argv, checkout)
    worktree = tmp_path / WORKTREE
    if start_task:
        fgraph(["start", "T-0001"], worktree)
    return worktree


def changed(where: Path, *names: str) -> None:
    """Write each file with a change and a newline, its parents made; commit nothing."""
    for name in names:
        (where / name).parent.mkdir(parents=True, exist_ok=True)
        (where / name).write_text("a change\n", encoding="utf-8")


@pytest.fixture(autouse=True)
def environment(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """The identity of every commit from the environment, and no git config of the machine."""
    for name, value in IDENTITY.items():
        monkeypatch.setenv(name, value)
    empty = tmp_path / "gitconfig"
    empty.touch()
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", str(empty))
    monkeypatch.setenv("GIT_CONFIG_NOSYSTEM", "1")


def commit(cwd: Path, *argv: str) -> Outcome:
    """The outcome of fgraph commit T-0001 with the arguments, run in cwd."""
    return fgraph(["commit", "T-0001", *argv], cwd)


@pytest.fixture
def worktree(tmp_path: Path) -> Path:
    """The Task names src/named.py; other.txt is tracked on main and changed there, uncommitted."""
    worktree = started_task(tmp_path, NAMED)
    checkout = tmp_path / "project"
    (checkout / "other.txt").write_text("committed\n", encoding="utf-8")
    git(checkout, "add", "other.txt")
    git(checkout, "commit", "--quiet", "--message", "chore: add other")
    changed(checkout, "other.txt")
    changed(worktree, "src/named.py")
    return worktree


class TestTheDirtyCheckoutOfMain:
    @XFAIL
    def test_a_tracked_file_changed_there_is_named_by_one_warning(self, worktree: Path) -> None:
        outcome = commit(worktree, *MESSAGE)
        assert (outcome.status, outcome.err) == (0, WARNING.format(files="other.txt"))

    @XFAIL
    def test_untracked_and_tracked_files_are_named_in_order(
        self, worktree: Path, tmp_path: Path
    ) -> None:
        changed(tmp_path / "project", "new.txt")
        outcome = commit(worktree, *MESSAGE)
        assert (outcome.status, outcome.err) == (0, WARNING.format(files="new.txt, other.txt"))

    def test_it_exits_0_and_says_the_sha_of_the_commit(self, worktree: Path) -> None:
        outcome = commit(worktree, *MESSAGE)
        sha = git(worktree, "rev-parse", "HEAD")
        assert (outcome.status, outcome.out) == (0, f"committed T-0001 of S-0001 at {sha}\n")

    def test_the_commit_holds_the_named_file_alone(self, worktree: Path) -> None:
        commit(worktree, *MESSAGE)
        files = git(worktree, "show", "--name-only", "--format=", "HEAD").splitlines()
        assert files == ["src/named.py"]

    def test_other_txt_stays_as_it_was_changed(self, worktree: Path, tmp_path: Path) -> None:
        commit(worktree, *MESSAGE)
        assert git(tmp_path / "project", "status", "--porcelain") == "M other.txt"

    def test_a_clean_checkout_says_nothing(self, tmp_path: Path) -> None:
        worktree = started_task(tmp_path, NAMED)
        changed(worktree, "src/named.py")
        assert commit(worktree, *MESSAGE).err == ""

    def test_a_path_git_ignores_there_says_nothing(self, tmp_path: Path) -> None:
        worktree = started_task(tmp_path, NAMED)
        checkout = tmp_path / "project"
        (checkout / ".gitignore").write_text("local/\n", encoding="utf-8")
        git(checkout, "add", ".gitignore")
        git(checkout, "commit", "--quiet", "--message", "chore: ignore local")
        changed(checkout, "local/notes.txt")
        changed(worktree, "src/named.py")
        assert commit(worktree, *MESSAGE).err == ""
