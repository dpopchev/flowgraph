"""The criterion of B-0029: with the development on, a commit the repository lacks is refused.

Run end to end through `run` on the fake of the port of git, tests/functional/fake_git.py; no git
process is started (F-0047#1).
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
ADD_TASK = ["add", "task", "a title", "--parent", "S-0001", "--output", "work.txt main.txt"]
WORKTREE = Path("project.worktrees") / "S-0001-raise-the-stories-fgraph"
BRANCH = "wi/S-0001-raise-the-stories-fgraph"
ON = "[development]\nenabled = true\n"
UNKNOWN = "c6e0f15"
NOT_HELD = "fgraph: error: {id} cannot complete: the repository holds no commit {sha}"


def fgraph(argv: Sequence[str], cwd: Path, repo: FakeGit, **effects: Unpack[Effects]) -> Outcome:
    """Run the command in cwd on the repository of the test, given those effects."""
    return fgraph_on_fake(argv, cwd, repo, **effects)


@pytest.fixture
def repo(tmp_path: Path) -> FakeGit:
    """The repository of the test, its checkout of main at tmp_path / "project"."""
    return FakeGit(tmp_path / "project")


def not_held(item: str, sha: str) -> str:
    """The last line of a refusal of a commit the repository does not hold."""
    return NOT_HELD.format(id=item, sha=sha)


def started_task(repo: FakeGit, check: str) -> Path:
    """The worktree of a started Story that holds T-0001, started, whose check is the command."""
    checkout = repo.checkout
    record = checkout / ".fgraph"
    record.mkdir(parents=True)
    (record / "config.toml").write_text(ON, encoding="utf-8")
    repo.commit_all(checkout, "chore: turn the development on")
    add_task = [*ADD_TASK, "--check", check]
    for argv in (ADD_STORY, add_task, ["start", "S-0001"]):
        fgraph(argv, checkout, repo, **GATED)
    worktree = repo.checkout.parent / WORKTREE
    fgraph(["start", "T-0001"], worktree, repo, **GATED)
    return worktree


def commit_file(cwd: Path, repo: FakeGit, name: str) -> str:
    """Write a file in cwd and commit it alone; the sha of the commit."""
    (cwd / name).write_text("text\n", encoding="utf-8")
    return repo.commit_all(cwd, f"feat: add {name}", name)


def complete_at(cwd: Path, repo: FakeGit, sha: str, item: str = "T-0001") -> Outcome:
    """Complete the item in cwd at the commit given."""
    return fgraph(["complete", item, "--commit", sha], cwd, repo, **GATED)


@pytest.fixture
def worktree(repo: FakeGit) -> Path:
    return started_task(repo, "true")


class TestATaskCompletedAtACommitTheRepositoryDoesNotHold:
    def test_complete_exits_with_two_and_names_the_task_and_the_commit(
        self, worktree: Path, repo: FakeGit
    ) -> None:
        refused = complete_at(worktree, repo, UNKNOWN)
        assert (refused.status, refused.err.splitlines()[-1:]) == (
            2,
            [not_held("T-0001", UNKNOWN)],
        )

    def test_the_branch_stays_on_the_commit_it_was_on(self, worktree: Path, repo: FakeGit) -> None:
        before = repo.head(worktree).sha
        complete_at(worktree, repo, UNKNOWN)
        assert repo.head(worktree).sha == before

    def test_the_task_stays_started(self, worktree: Path, repo: FakeGit) -> None:
        complete_at(worktree, repo, UNKNOWN)
        assert f"  S-0001  0/1 T  {TITLE}\n" in fgraph(["status"], worktree, repo, **GATED).out


def test_the_check_of_the_task_is_not_run_for_a_commit_the_repository_does_not_hold(
    repo: FakeGit,
) -> None:
    worktree = started_task(repo, "exit 3")
    refused = complete_at(worktree, repo, UNKNOWN)
    assert refused.err.splitlines()[-1:] == [not_held("T-0001", UNKNOWN)]


class TestAStoryCompletedOnMainAtACommitTheRepositoryDoesNotHold:
    @pytest.fixture
    def merged(self, repo: FakeGit) -> Path:
        worktree = started_task(repo, "true")
        done = commit_file(worktree, repo, "work.txt")
        complete_at(worktree, repo, done)
        checkout = repo.checkout
        repo.merge_branch(checkout, BRANCH, "feat: land S-0001")
        return checkout

    def test_complete_exits_with_two_and_names_the_story_and_the_commit(
        self, merged: Path, repo: FakeGit
    ) -> None:
        refused = complete_at(merged, repo, UNKNOWN, "S-0001")
        assert (refused.status, refused.err.splitlines()[-1:]) == (
            2,
            [not_held("S-0001", UNKNOWN)],
        )

    def test_the_checkout_stays_on_the_commit_it_was_on(self, merged: Path, repo: FakeGit) -> None:
        before = repo.head(merged).sha
        complete_at(merged, repo, UNKNOWN, "S-0001")
        assert repo.head(merged).sha == before


def test_a_task_of_a_record_git_ignores_is_refused_the_same(repo: FakeGit) -> None:
    checkout = repo.checkout
    (checkout / ".gitignore").write_text(".fgraph/\n", encoding="utf-8")
    repo.ignore(".fgraph/")
    repo.commit_all(checkout, "first", ".gitignore")
    (checkout / ".fgraph").mkdir()
    (checkout / ".fgraph" / "config.toml").write_text(ON, encoding="utf-8")
    add_task = [*ADD_TASK, "--check", "true"]
    for argv in (ADD_STORY, add_task, ["start", "S-0001"], ["start", "T-0001"]):
        fgraph(argv, checkout, repo, **GATED)
    refused = complete_at(checkout, repo, UNKNOWN)
    assert (refused.status, refused.err.splitlines()[-1:]) == (2, [not_held("T-0001", UNKNOWN)])


@pytest.mark.parametrize("length", [40, 7], ids=["whole", "short"])
def test_a_task_completed_at_the_commit_its_branch_is_on_is_completed(
    worktree: Path, repo: FakeGit, length: int
) -> None:
    commit_file(worktree, repo, "work.txt")
    sha = repo.head(worktree).sha[:length]
    done = complete_at(worktree, repo, sha)
    assert (done.status, done.out) == (0, f"completed T-0001 of S-0001 at {sha}\n")


def test_a_task_completed_at_a_commit_of_main_its_branch_does_not_hold_is_completed(
    worktree: Path, repo: FakeGit
) -> None:
    checkout = repo.checkout
    sha = commit_file(checkout, repo, "main.txt")
    done = complete_at(worktree, repo, sha)
    assert done.status == 0


def test_any_sha_is_taken_with_the_development_off(repo: FakeGit) -> None:
    checkout = repo.checkout
    repo.commit_all(checkout, "first")
    for argv in (ADD_STORY, ADD_TASK, ["start", "S-0001"], ["start", "T-0001"]):
        fgraph(argv, checkout, repo, **GATED)
    done = complete_at(checkout, repo, UNKNOWN)
    assert (done.status, done.out) == (0, f"completed T-0001 of S-0001 at {UNKNOWN}\n")


def test_any_sha_is_taken_outside_a_git_work_tree(repo: FakeGit) -> None:
    plain = repo.checkout.parent / "plain"
    (plain / ".fgraph").mkdir(parents=True)
    (plain / ".fgraph" / "config.toml").write_text(ON, encoding="utf-8")
    add_task = [*ADD_TASK, "--check", "true"]
    for argv in (ADD_STORY, add_task, ["start", "S-0001"], ["start", "T-0001"]):
        fgraph(argv, plain, repo, **GATED)
    done = complete_at(plain, repo, UNKNOWN)
    assert (done.status, done.out) == (0, f"completed T-0001 of S-0001 at {UNKNOWN}\n")


def test_a_text_that_is_no_sha_keeps_its_refusal(worktree: Path, repo: FakeGit) -> None:
    refused = complete_at(worktree, repo, "xyz")
    assert (refused.status, refused.err.splitlines()[-1:]) == (
        2,
        ["fgraph: error: 'xyz' is no commit: it is 7 to 40 hex digits"],
    )
