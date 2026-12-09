"""The criterion of branching at a start: the start is committed and its branch is checked out.

Run end to end through `run` on the fake of the port of git, tests/functional/fake_git.py; no
git process is started (F-0047#1).
"""

import re
from collections.abc import Sequence
from datetime import UTC, datetime
from pathlib import Path

import pytest

from tests.functional.command import Outcome, fgraph_on_fake
from tests.functional.fake_git import FakeGit, refuses

pytestmark = pytest.mark.functional

NOW = datetime(2026, 1, 1, tzinfo=UTC)
TITLE = "Raise the Stories fgraph lists from 0 to 1"
ADD_STORY = [
    *("add", "story", TITLE),
    *("--given", "a state", "--when", "an action", "--then", "another"),
]
ADD_TASK = [
    "add",
    "task",
    "a task title",
    "--parent",
    "S-0001",
    "--output",
    "an output",
    "--check",
    "make test",
]
BRANCH = "wi/S-0001-raise-the-stories-fgraph"


def fgraph(argv: Sequence[str], cwd: Path, repo: FakeGit) -> Outcome:
    """Run the command in cwd on the repository of the test."""
    return fgraph_on_fake(argv, cwd, repo)


def runs(cwd: Path, repo: FakeGit, *argvs: Sequence[str]) -> Outcome:
    """Run each command in cwd in turn on the repository of the test; the outcome of the last."""
    outcomes = [fgraph(argv, cwd, repo) for argv in argvs]
    return outcomes[-1]


def enable_development(project: Path) -> None:
    """Write `[development] enabled = true` as the config.toml of the record of the project."""
    record = project / ".fgraph"
    record.mkdir()
    (record / "config.toml").write_text("[development]\nenabled = true\n", encoding="utf-8")


@pytest.fixture
def repo(tmp_path: Path) -> FakeGit:
    """The repository of the test, its checkout of main at tmp_path / "project"."""
    return FakeGit(tmp_path / "project")


@pytest.fixture
def checkout(repo: FakeGit) -> Path:
    """The checkout of main whose commits hold a Story in Backlog with one Task.

    Its first commit holds the config.toml of the record, which turns the development on.
    """
    enable_development(repo.checkout)
    repo.commit_all(repo.checkout, "chore: turn the development on")
    runs(repo.checkout, repo, ADD_STORY, ADD_TASK)
    return repo.checkout


class TestAStoryStartedOnMain:
    @pytest.fixture
    def started(self, checkout: Path, repo: FakeGit) -> Outcome:
        return fgraph(["start", "S-0001"], checkout, repo)

    def test_start_exits_with_zero(self, started: Outcome) -> None:
        assert started.status == 0

    def test_start_names_the_branch_and_its_worktree(
        self, started: Outcome, tmp_path: Path
    ) -> None:
        worktree = tmp_path / "project.worktrees" / "S-0001-raise-the-stories-fgraph"
        assert started.out == f"started S-0001\nbranch {BRANCH} in {worktree}\n"

    def test_the_start_is_committed_on_main(self, started: Outcome, repo: FakeGit) -> None:
        assert repo.at("main").message == "fgraph: start S-0001 in the record"

    def test_the_commit_holds_only_the_file_of_the_story(
        self, started: Outcome, repo: FakeGit
    ) -> None:
        assert repo.changed_files("main") == [".fgraph/items/S-0001.toml"]

    def test_the_branch_is_at_the_commit_of_the_start(
        self, started: Outcome, repo: FakeGit
    ) -> None:
        assert repo.at(BRANCH).sha == repo.at("main").sha

    def test_the_branch_is_checked_out_in_its_worktree(
        self, started: Outcome, repo: FakeGit, tmp_path: Path
    ) -> None:
        worktree = tmp_path / "project.worktrees" / "S-0001-raise-the-stories-fgraph"
        assert repo.worktrees[worktree] == BRANCH


def test_a_slug_given_names_the_branch(checkout: Path, repo: FakeGit) -> None:
    fgraph(["start", "S-0001", "--slug", "branch-on-start"], checkout, repo)
    assert [name for name in repo.heads if name.startswith("wi/")] == ["wi/S-0001-branch-on-start"]


def test_a_change_beside_the_record_stays_out_of_the_commit(checkout: Path, repo: FakeGit) -> None:
    (checkout / "notes.txt").write_text("a change of the development\n", encoding="utf-8")
    fgraph(["start", "S-0001"], checkout, repo)
    assert repo.uncommitted(checkout) == ["notes.txt"]


class TestAStoryStartedOutsideAGitWorkTree:
    @pytest.fixture
    def started(self, tmp_path: Path) -> Outcome:
        path = tmp_path / "project"
        path.mkdir()
        enable_development(path)
        return runs(path, FakeGit(tmp_path / "elsewhere"), ADD_STORY, ADD_TASK, ["start", "S-0001"])

    def test_start_exits_with_zero(self, started: Outcome) -> None:
        assert started.status == 0

    def test_start_names_the_story_alone(self, started: Outcome) -> None:
        assert started.out == "started S-0001\n"

    def test_start_warns_that_no_branch_was_made(self, started: Outcome, tmp_path: Path) -> None:
        assert started.err == (
            f"fgraph: warning: no branch made: {tmp_path / 'project' / '.fgraph'}"
            " is not inside a git work tree\n"
        )


class TestAStartWhoseCommitGitRefuses:
    @pytest.fixture
    def refused(self, checkout: Path, repo: FakeGit) -> Outcome:
        refusing = repo.open_git_but(commit_files=refuses("git commit failed: refused by the hook"))
        return fgraph_on_fake(["start", "S-0001"], checkout, repo, open_git=refusing)

    def test_start_exits_with_two(self, refused: Outcome) -> None:
        assert refused.status == 2

    def test_start_names_the_git_error(self, refused: Outcome) -> None:
        assert refused.err.splitlines()[-1] == (
            "fgraph: error: git commit failed: refused by the hook"
        )

    def test_the_file_of_the_story_is_put_back_as_it_was(
        self, refused: Outcome, checkout: Path, repo: FakeGit
    ) -> None:
        assert repo.uncommitted(checkout) == []


class TestAStartWhoseWorktreeGitRefuses:
    @pytest.fixture
    def refused(self, checkout: Path, repo: FakeGit) -> Outcome:
        error = "git worktree add failed: fatal: the folder already exists"
        refusing = repo.open_git_but(add_worktree=refuses(error))
        return fgraph_on_fake(["start", "S-0001"], checkout, repo, open_git=refusing)

    def test_start_exits_with_two(self, refused: Outcome) -> None:
        assert refused.status == 2

    def test_start_names_the_git_error_and_that_the_start_stays(self, refused: Outcome) -> None:
        assert re.fullmatch(
            r"fgraph: error: git worktree add failed: fatal: the folder already exists"
            r" -- S-0001 is started at [0-9a-f]{7}, its branch is not",
            refused.err.splitlines()[-1],
        )

    def test_the_start_stays_committed_on_main(self, refused: Outcome, repo: FakeGit) -> None:
        assert repo.at("main").message == "fgraph: start S-0001 in the record"


@pytest.mark.parametrize(
    ("argvs", "error"),
    [
        (
            [["start", "S-0001", "--slug", "Bad Slug"]],
            "'Bad Slug' is no slug: it is lower-case letters and digits joined by hyphens",
        ),
        (
            [["start", "S-0001"], ["start", "T-0001", "--slug", "a-slug"]],
            "--slug names the branch of a work item: T-0001 is a Task",
        ),
    ],
    ids=["slug-of-another-character", "slug-for-a-task"],
)
def test_a_slug_refused_exits_with_two_and_names_why(
    argvs: list[list[str]], error: str, checkout: Path, repo: FakeGit
) -> None:
    outcome = runs(checkout, repo, *argvs)
    assert (outcome.status, outcome.err.splitlines()[-1]) == (2, f"fgraph: error: {error}")
