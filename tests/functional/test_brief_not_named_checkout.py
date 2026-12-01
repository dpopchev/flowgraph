"""The criterion of B-0051: fgraph brief --not-named lists the dirty paths of the checkout of main.

Run end to end through `run` on a real git repository in a temporary directory, never a faked
git; the identity of its commits comes from the environment and no git config is read. The
Task is started in the worktree of its Story, where its work is.
"""

import subprocess
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

import pytest

from flowgraph.cli import open_files, open_git, read_config, run

pytestmark = pytest.mark.functional

XFAIL = pytest.mark.xfail(
    strict=True,
    reason="B-0051: --not-named reads the worktree alone and says nothing of the checkout of main",
)
NOW = datetime(2026, 1, 1, tzinfo=UTC)
CRITERION = ("--given", "a state", "--when", "an action", "--then", "another")
TITLE = "Raise the Stories fgraph lists from 0 to 1"
ADD_STORY = ["add", "story", TITLE, *CRITERION]
WORKTREE = Path("project.worktrees") / "S-0001-raise-the-stories-fgraph"
ON = "[development]\nenabled = true\n"
IDENTITY = {
    "GIT_AUTHOR_NAME": "a developer",
    "GIT_AUTHOR_EMAIL": "developer@example.com",
    "GIT_COMMITTER_NAME": "a developer",
    "GIT_COMMITTER_EMAIL": "developer@example.com",
}
MAIN_TXT = "checkout of main: main.txt\n"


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


def started_task(tmp_path: Path, output: str) -> Path:
    """The worktree of a started Story whose T-0001 has the output, started."""
    checkout = tmp_path / "project"
    record = checkout / ".fgraph"
    record.mkdir(parents=True)
    git(checkout, "init", "--quiet", "--initial-branch", "main")
    (record / "config.toml").write_text(ON, encoding="utf-8")
    git(checkout, "add", ".fgraph/config.toml")
    git(checkout, "commit", "--quiet", "--message", "chore: turn the development on")
    add_task = ["add", "task", "a title", "--parent", "S-0001", "--output", output]
    for argv in (ADD_STORY, [*add_task, "--check", "true"], ["start", "S-0001"]):
        fgraph(argv, checkout)
    worktree = tmp_path / WORKTREE
    fgraph(["start", "T-0001"], worktree)
    return worktree


def changed(where: Path, *names: str) -> None:
    """Write each file with a change and a newline, its parents made; commit nothing."""
    for name in names:
        (where / name).parent.mkdir(parents=True, exist_ok=True)
        (where / name).write_text("a change\n", encoding="utf-8")


def dirty_main(checkout: Path, *names: str) -> None:
    """Commit each file on main with a first text, then change it in the checkout."""
    for name in names:
        (checkout / name).parent.mkdir(parents=True, exist_ok=True)
        (checkout / name).write_text("first\n", encoding="utf-8")
    git(checkout, "add", *names)
    git(checkout, "commit", "--quiet", "--message", "docs: add the files")
    changed(checkout, *names)


def dirty_worktree(
    tmp_path: Path, worktree_files: Sequence[str], main_files: Sequence[str]
) -> Path:
    """The worktree of a started Story with the files changed, and the files of main dirty."""
    worktree = started_task(tmp_path, "changed: src/named.py")
    changed(worktree, *worktree_files)
    if main_files:
        dirty_main(tmp_path / "project", *main_files)
    return worktree


def not_named(cwd: Path, *argv: str) -> Outcome:
    """The outcome of fgraph brief S-0001 --not-named with the arguments, run in cwd."""
    return fgraph(["brief", "S-0001", "--not-named", *argv], cwd)


@pytest.fixture(autouse=True)
def environment(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """The identity of every commit from the environment, and no git config of the machine."""
    for name, value in IDENTITY.items():
        monkeypatch.setenv(name, value)
    empty = tmp_path / "gitconfig"
    empty.touch()
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", str(empty))
    monkeypatch.setenv("GIT_CONFIG_NOSYSTEM", "1")


class TestTheDirtyPathsOfTheCheckoutOfMain:
    @XFAIL
    def test_run_in_the_checkout_it_lists_the_worktree_and_the_dirty_main(
        self, tmp_path: Path
    ) -> None:
        dirty_worktree(tmp_path, ("src/named.py", "other.txt"), ("main.txt",))
        listed = not_named(tmp_path / "project")
        assert (listed.status, listed.out, listed.err) == (0, "other.txt\n", MAIN_TXT)

    @XFAIL
    def test_run_in_the_worktree_it_says_the_dirty_main_on_the_error_output(
        self, tmp_path: Path
    ) -> None:
        worktree = dirty_worktree(tmp_path, ("src/named.py", "other.txt"), ("main.txt",))
        assert not_named(worktree).err == MAIN_TXT

    @XFAIL
    def test_with_format_json_it_says_the_dirty_main_on_the_error_output(
        self, tmp_path: Path
    ) -> None:
        worktree = dirty_worktree(tmp_path, ("src/named.py", "other.txt"), ("main.txt",))
        listed = not_named(worktree, "--format", "json")
        assert (listed.out, listed.err) == ('["other.txt"]\n', MAIN_TXT)

    @XFAIL
    def test_a_file_the_brief_names_changed_in_the_checkout_is_said_too(
        self, tmp_path: Path
    ) -> None:
        worktree = dirty_worktree(
            tmp_path, ("src/named.py", "other.txt"), ("main.txt", "src/named.py")
        )
        listed = not_named(worktree)
        assert listed.err == MAIN_TXT + "checkout of main: src/named.py\n"

    @XFAIL
    def test_with_nothing_unnamed_in_the_worktree_the_named_dirty_file_is_said(
        self, tmp_path: Path
    ) -> None:
        worktree = dirty_worktree(tmp_path, ("src/named.py",), ("src/named.py",))
        listed = not_named(worktree)
        assert (listed.out, listed.err) == ("", "checkout of main: src/named.py\n")


class TestNothingIsSaidWhenNothingIsDirty:
    def test_a_clean_checkout_says_nothing_on_the_error_output(self, tmp_path: Path) -> None:
        worktree = dirty_worktree(tmp_path, ("other.txt",), ())
        assert not_named(worktree).err == ""

    def test_a_path_git_ignores_on_main_is_not_said(self, tmp_path: Path) -> None:
        worktree = dirty_worktree(tmp_path, ("other.txt",), ())
        checkout = tmp_path / "project"
        (checkout / ".gitignore").write_text("local/\n", encoding="utf-8")
        git(checkout, "add", ".gitignore")
        git(checkout, "commit", "--quiet", "--message", "chore: ignore local")
        changed(checkout, "local/notes.txt")
        assert not_named(worktree).err == ""

    def test_a_file_of_the_record_changed_in_the_checkout_is_not_said(self, tmp_path: Path) -> None:
        worktree = dirty_worktree(tmp_path, ("other.txt",), ())
        config = tmp_path / "project" / ".fgraph" / "config.toml"
        config.write_text(config.read_text(encoding="utf-8") + "# a note\n", encoding="utf-8")
        assert not_named(worktree).err == ""

    def test_the_run_writes_nothing_in_the_checkout(self, tmp_path: Path) -> None:
        dirty_worktree(tmp_path, ("src/named.py", "other.txt"), ("main.txt",))
        checkout = tmp_path / "project"
        before = (git(checkout, "rev-parse", "HEAD"), git(checkout, "status", "--porcelain"))
        not_named(checkout)
        assert (
            git(checkout, "rev-parse", "HEAD"),
            git(checkout, "status", "--porcelain"),
        ) == before
