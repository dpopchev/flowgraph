"""The criterion of S-0161: fgraph commit commits the files the brief of a started Task names.

Run end to end through `run` on the fake of the port of git, tests/functional/fake_git.py; no git
process is started (F-0047#1). The Task is started in the worktree of its Story, where its work is.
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


NAMED = "changed: src/named.py"


def commit(cwd: Path, repo: FakeGit, *argv: str) -> Outcome:
    """The outcome of fgraph commit T-0001 with the arguments, run in cwd."""
    return fgraph(["commit", "T-0001", *argv], cwd, repo, **UNCHECKED)


def last(outcome: Outcome) -> tuple[int, list[str]]:
    """The exit status of the outcome and the last line of its error output."""
    return (outcome.status, outcome.err.splitlines()[-1:])


class TestTheCommitOfAStartedTask:
    @pytest.fixture
    def worktree(self, repo: FakeGit) -> Path:
        worktree = started_task(repo, "changed: src/named.py and tests/test_named.py")
        changed(worktree, "src/named.py", "tests/test_named.py")
        return worktree

    @pytest.fixture
    def committed(self, worktree: Path, repo: FakeGit) -> Outcome:
        return commit(worktree, repo, *MESSAGE)

    def test_it_exits_0(self, committed: Outcome) -> None:
        assert committed.status == 0

    def test_it_says_the_sha_of_the_commit(
        self, committed: Outcome, worktree: Path, repo: FakeGit
    ) -> None:
        sha = repo.head(worktree).sha
        assert committed.out == f"committed T-0001 of S-0001 at {sha}\n"

    def test_its_subject_cites_the_work_item_and_the_task(
        self, committed: Outcome, worktree: Path, repo: FakeGit
    ) -> None:
        assert repo.head(worktree).message == "feat: name the files (S-0001, T-0001)"

    def test_it_holds_the_two_files_alone(
        self, committed: Outcome, worktree: Path, repo: FakeGit
    ) -> None:
        files = repo.changed_files(repo.head(worktree).sha)
        assert files == ["src/named.py", "tests/test_named.py"]

    def test_it_leaves_the_work_tree_clean(
        self, committed: Outcome, worktree: Path, repo: FakeGit
    ) -> None:
        assert repo.uncommitted(worktree) == []


class TestTheCommitRefused:
    def test_a_changed_file_the_brief_does_not_name_refuses_the_commit(self, repo: FakeGit) -> None:
        worktree = started_task(repo, NAMED)
        changed(worktree, "src/named.py", "other.txt")
        said = (
            "fgraph: error: T-0001 cannot commit: its brief does not name other.txt -- "
            "nothing is committed; take each back or have the brief name it"
        )
        assert last(commit(worktree, repo, *MESSAGE)) == (2, [said])

    def test_a_prose_word_of_a_bare_directory_names_no_file_under_it(self, repo: FakeGit) -> None:
        worktree = started_task(
            repo,
            "changed: tests/named.py",
            description=(
                "One file: tests/named.py. The change of T-1015 under src/: do not touch it. "
                "Out of bounds: every file but this one."
            ),
        )
        changed(worktree, "tests/named.py", "src/other.py")
        said = (
            "fgraph: error: T-0001 cannot commit: its brief does not name src/other.py -- "
            "nothing is committed; take each back or have the brief name it"
        )
        assert last(commit(worktree, repo, *MESSAGE)) == (2, [said])

    def test_nothing_changed_refuses_the_commit(self, repo: FakeGit) -> None:
        worktree = started_task(repo, NAMED)
        said = f"fgraph: error: T-0001 has nothing to commit: no file is changed in {worktree}"
        assert last(commit(worktree, repo, *MESSAGE)) == (2, [said])

    def test_a_task_not_started_refuses_the_commit(self, repo: FakeGit) -> None:
        worktree = started_task(repo, NAMED, start_task=False)
        changed(worktree, "src/named.py")
        said = (
            "fgraph: error: T-0001 is not started: "
            "fgraph commit commits the work of the Task started"
        )
        assert last(commit(worktree, repo, *MESSAGE)) == (2, [said])

    def test_a_blank_message_refuses_the_commit(self, repo: FakeGit) -> None:
        worktree = started_task(repo, NAMED)
        changed(worktree, "src/named.py")
        assert last(commit(worktree, repo, "--message", "  ")) == (
            2,
            ["fgraph: error: message is empty"],
        )

    def test_main_refuses_the_commit_naming_the_worktree(self, repo: FakeGit) -> None:
        worktree = started_task(repo, NAMED)
        changed(worktree, "src/named.py")
        said = (
            f"fgraph: error: S-0001 is started: its Tasks are written in its worktree, {worktree}"
        )
        assert last(commit(repo.checkout, repo, *MESSAGE)) == (2, [said])

    def test_head_is_where_it_was_after_a_refusal(self, repo: FakeGit) -> None:
        worktree = started_task(repo, NAMED)
        changed(worktree, "src/named.py", "other.txt")
        before = repo.head(worktree).sha
        commit(worktree, repo, *MESSAGE)
        assert repo.head(worktree).sha == before
