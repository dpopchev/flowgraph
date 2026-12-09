"""The criterion of U-0023: a run() given no run_check refuses to run the check of a Task.

As the default of run_gate does, the default of run_check raises an AssertionError before anything
is written, so no run passes a check it did not run. Run end to end through `run` on the fake of
the port of git, tests/functional/fake_git.py, no git process started (F-0047#1); each test gives
its own runner, or none.
"""

import contextlib
from collections.abc import Sequence
from datetime import UTC, datetime
from functools import partial
from pathlib import Path

import pytest

from flowgraph.development import RunGate
from tests.functional.command import Outcome, fgraph_on_fake
from tests.functional.fake_git import FakeGit

pytestmark = pytest.mark.functional

NOW = datetime(2026, 1, 1, tzinfo=UTC)
CRITERION = ("--given", "a state", "--when", "an action", "--then", "another")
TITLE = "Raise the Stories fgraph lists from 0 to 1"
ADD_STORY = ["add", "story", TITLE, *CRITERION]
WORKTREE = Path("project.worktrees") / "S-0001-raise-the-stories-fgraph"
ON = "[development]\nenabled = true\n"
CHECK = "make test"


def with_runner(
    argv: Sequence[str], cwd: Path, repo: FakeGit, runner: RunGate | None = None
) -> Outcome:
    """Run the command in cwd with the runner of the check, or with none when runner is None."""
    call = fgraph_on_fake if runner is None else partial(fgraph_on_fake, run_check=runner)
    return call(argv, cwd, repo)


def started_task(repo: FakeGit, check: str) -> Path:
    """The worktree of a started Story that holds T-0001, started, whose check is the command."""
    checkout = repo.checkout
    record = checkout / ".fgraph"
    record.mkdir(parents=True)
    (record / "config.toml").write_text(ON, encoding="utf-8")
    repo.commit_all(checkout, "chore: turn the development on")
    add_task = ["add", "task", "a title", "--parent", "S-0001", "--output", "an output"]
    for argv in (ADD_STORY, [*add_task, "--check", check], ["start", "S-0001"]):
        with_runner(argv, checkout, repo)
    worktree = checkout.parent / WORKTREE
    with_runner(["start", "T-0001"], worktree, repo)
    return worktree


def complete(worktree: Path, repo: FakeGit, runner: RunGate | None = None) -> Outcome:
    """Complete T-0001 in the worktree, at the commit its branch is on, given the runner."""
    head = repo.head(worktree).sha
    return with_runner(["complete", "T-0001", "--commit", head], worktree, repo, runner)


@pytest.fixture
def repo(tmp_path: Path) -> FakeGit:
    """The repository of the test, its checkout of main at tmp_path / "project"."""
    return FakeGit(tmp_path / "project")


def test_a_run_given_no_run_check_refuses_the_check_of_a_started_task(repo: FakeGit) -> None:
    worktree = started_task(repo, CHECK)
    with pytest.raises(
        AssertionError, match=r"^run\(\) was given no run_check to run 'make test' in "
    ):
        complete(worktree, repo)


def test_a_refused_complete_leaves_the_task_started(repo: FakeGit) -> None:
    worktree = started_task(repo, CHECK)
    with contextlib.suppress(AssertionError):
        complete(worktree, repo)
    assert f"  S-0001  0/1 T  {TITLE}\n" in with_runner(["status"], worktree, repo).out


def test_a_refused_complete_writes_no_commit(repo: FakeGit) -> None:
    worktree = started_task(repo, CHECK)
    before = repo.head(worktree).sha
    with contextlib.suppress(AssertionError):
        complete(worktree, repo)
    assert repo.head(worktree).sha == before


def test_a_run_given_a_passing_runner_completes_the_task_with_exit_zero(repo: FakeGit) -> None:
    worktree = started_task(repo, CHECK)
    assert complete(worktree, repo, lambda command, directory: 0).status == 0


def test_a_run_given_a_runner_asks_it_the_command_once(repo: FakeGit) -> None:
    worktree = started_task(repo, CHECK)
    asked: list[str] = []

    def runner(command: str, directory: Path) -> int:
        asked.append(command)
        return 0

    complete(worktree, repo, runner)
    assert asked == [CHECK]


def test_a_run_given_no_runner_completes_a_task_that_holds_no_check(
    tmp_path: Path, repo: FakeGit
) -> None:
    plain = tmp_path / "plain"
    plain.mkdir()
    with_runner(ADD_STORY, plain, repo)
    with_runner(
        ["add", "task", "a title", "--parent", "S-0001", "--output", "an output"], plain, repo
    )
    with_runner(["start", "S-0001"], plain, repo)
    with_runner(["start", "T-0001"], plain, repo)
    completed = with_runner(["complete", "T-0001", "--commit", "abc1234"], plain, repo)
    assert completed.status == 0
