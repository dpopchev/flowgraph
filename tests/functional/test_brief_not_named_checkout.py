"""The criterion of B-0051: fgraph brief --not-named lists the dirty paths of the checkout of main.

Run end to end through `run` on the fake of the port of git, tests/functional/fake_git.py; no git
process is started (F-0047#1). The
Task is started in the worktree of its Story, where its work is.
"""

from collections.abc import Sequence
from datetime import UTC, datetime
from pathlib import Path
from typing import Unpack

import pytest

from tests.functional.command import Effects, Outcome, fgraph_on_fake
from tests.functional.fake_git import FakeGit

pytestmark = pytest.mark.functional

NOW = datetime(2026, 1, 1, tzinfo=UTC)
CRITERION = ("--given", "a state", "--when", "an action", "--then", "another")
TITLE = "Raise the Stories fgraph lists from 0 to 1"
ADD_STORY = ["add", "story", TITLE, *CRITERION]
WORKTREE = Path("project.worktrees") / "S-0001-raise-the-stories-fgraph"
ON = "[development]\nenabled = true\n"
MAIN_TXT = "checkout of main: main.txt\n"


def fgraph(argv: Sequence[str], cwd: Path, repo: FakeGit, **effects: Unpack[Effects]) -> Outcome:
    """Run the command in cwd on the repository of the test, given those effects."""
    return fgraph_on_fake(argv, cwd, repo, **effects)


@pytest.fixture
def repo(tmp_path: Path) -> FakeGit:
    """The repository of the test, its checkout of main at tmp_path / "project"."""
    return FakeGit(tmp_path / "project")


def started_task(tmp_path: Path, output: str, repo: FakeGit) -> Path:
    """The worktree of a started Story whose T-0001 has the output, started."""
    checkout = repo.checkout
    record = checkout / ".fgraph"
    record.mkdir(parents=True)
    (record / "config.toml").write_text(ON, encoding="utf-8")
    repo.commit_all(checkout, "chore: turn the development on")
    add_task = ["add", "task", "a title", "--parent", "S-0001", "--output", output]
    for argv in (ADD_STORY, [*add_task, "--check", "true"], ["start", "S-0001"]):
        fgraph(argv, checkout, repo)
    worktree = tmp_path / WORKTREE
    fgraph(["start", "T-0001"], worktree, repo)
    return worktree


def changed(where: Path, *names: str) -> None:
    """Write each file with a change and a newline, its parents made; commit nothing."""
    for name in names:
        (where / name).parent.mkdir(parents=True, exist_ok=True)
        (where / name).write_text("a change\n", encoding="utf-8")


def dirty_main(checkout: Path, repo: FakeGit, *names: str) -> None:
    """Commit each file on main with a first text, then change it in the checkout."""
    for name in names:
        (checkout / name).parent.mkdir(parents=True, exist_ok=True)
        (checkout / name).write_text("first\n", encoding="utf-8")
    repo.commit_all(checkout, "docs: add the files", *names)
    changed(checkout, *names)


def dirty_worktree(
    tmp_path: Path, worktree_files: Sequence[str], main_files: Sequence[str], repo: FakeGit
) -> Path:
    """The worktree of a started Story with the files changed, and the files of main dirty."""
    worktree = started_task(tmp_path, "changed: src/named.py", repo)
    changed(worktree, *worktree_files)
    if main_files:
        dirty_main(repo.checkout, repo, *main_files)
    return worktree


def not_named(cwd: Path, repo: FakeGit, *argv: str) -> Outcome:
    """The outcome of fgraph brief S-0001 --not-named with the arguments, run in cwd."""
    return fgraph(["brief", "S-0001", "--not-named", *argv], cwd, repo)


class TestTheDirtyPathsOfTheCheckoutOfMain:
    def test_run_in_the_checkout_it_lists_the_worktree_and_the_dirty_main(
        self, tmp_path: Path, repo: FakeGit
    ) -> None:
        dirty_worktree(tmp_path, ("src/named.py", "other.txt"), ("main.txt",), repo)
        listed = not_named(repo.checkout, repo)
        assert (listed.status, listed.out, listed.err) == (0, "other.txt\n", MAIN_TXT)

    def test_run_in_the_worktree_it_says_the_dirty_main_on_the_error_output(
        self, tmp_path: Path, repo: FakeGit
    ) -> None:
        worktree = dirty_worktree(tmp_path, ("src/named.py", "other.txt"), ("main.txt",), repo)
        assert not_named(worktree, repo).err == MAIN_TXT

    def test_with_format_json_it_says_the_dirty_main_on_the_error_output(
        self, tmp_path: Path, repo: FakeGit
    ) -> None:
        worktree = dirty_worktree(tmp_path, ("src/named.py", "other.txt"), ("main.txt",), repo)
        listed = not_named(worktree, repo, "--format", "json")
        assert (listed.out, listed.err) == ('["other.txt"]\n', MAIN_TXT)

    def test_a_file_the_brief_names_changed_in_the_checkout_is_said_too(
        self, tmp_path: Path, repo: FakeGit
    ) -> None:
        worktree = dirty_worktree(
            tmp_path, ("src/named.py", "other.txt"), ("main.txt", "src/named.py"), repo
        )
        listed = not_named(worktree, repo)
        assert listed.err == MAIN_TXT + "checkout of main: src/named.py\n"

    def test_with_nothing_unnamed_in_the_worktree_the_named_dirty_file_is_said(
        self, tmp_path: Path, repo: FakeGit
    ) -> None:
        worktree = dirty_worktree(tmp_path, ("src/named.py",), ("src/named.py",), repo)
        listed = not_named(worktree, repo)
        assert (listed.out, listed.err) == ("", "checkout of main: src/named.py\n")


class TestNothingIsSaidWhenNothingIsDirty:
    def test_a_clean_checkout_says_nothing_on_the_error_output(
        self, tmp_path: Path, repo: FakeGit
    ) -> None:
        worktree = dirty_worktree(tmp_path, ("other.txt",), (), repo)
        assert not_named(worktree, repo).err == ""

    def test_a_path_git_ignores_on_main_is_not_said(self, tmp_path: Path, repo: FakeGit) -> None:
        worktree = dirty_worktree(tmp_path, ("other.txt",), (), repo)
        checkout = repo.checkout
        (checkout / ".gitignore").write_text("local/\n", encoding="utf-8")
        repo.commit_all(checkout, "chore: ignore local", ".gitignore")
        repo.ignore("local/")
        changed(checkout, "local/notes.txt")
        assert not_named(worktree, repo).err == ""

    def test_a_file_of_the_record_changed_in_the_checkout_is_not_said(
        self, tmp_path: Path, repo: FakeGit
    ) -> None:
        worktree = dirty_worktree(tmp_path, ("other.txt",), (), repo)
        config = repo.checkout / ".fgraph" / "config.toml"
        config.write_text(config.read_text(encoding="utf-8") + "# a note\n", encoding="utf-8")
        assert not_named(worktree, repo).err == ""

    def test_the_run_writes_nothing_in_the_checkout(self, tmp_path: Path, repo: FakeGit) -> None:
        dirty_worktree(tmp_path, ("src/named.py", "other.txt"), ("main.txt",), repo)
        checkout = repo.checkout
        before = (repo.head(checkout).sha, repo.uncommitted(checkout))
        not_named(checkout, repo)
        assert (
            repo.head(checkout).sha,
            repo.uncommitted(checkout),
        ) == before
