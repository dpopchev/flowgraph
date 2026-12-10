"""The criterion of S-0114: fgraph status marks a started work item whose Tasks are all completed.

The record turns the development on and holds S-0001 started with its one Task completed and
S-0002 started with one Task completed and one in Backlog, each Task completed in the worktree of
its branch. Status and watch mark `@` the line of the first, not that of the second, and the JSON
lists the first under `ready_for_review`. With the development off the same mark is shown. Run
end to end through `run` on the fake of the port of git, tests/functional/fake_git.py; no git
process is started (F-0047#1).
"""

import json
from collections.abc import Sequence
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import pytest

from tests.functional.command import Effects, Outcome, fgraph_on_fake
from tests.functional.fake_git import FakeGit

pytestmark = pytest.mark.functional

UNCHECKED: Effects = {"run_check": lambda command, directory: 0}

NOW = datetime(2026, 1, 1, tzinfo=UTC)
CRITERION = ("--given", "a state", "--when", "an action", "--then", "another")
DEVELOPMENT_ON = "[development]\nenabled = true\n"
READY = "@ S-0001  1/1 T  title 1"
NOT_READY = "  S-0002  1/2 T  title 2"


def fgraph(argv: Sequence[str], cwd: Path, repo: FakeGit) -> Outcome:
    """Run the command in cwd on the repository of the test, its checks unrun."""
    return fgraph_on_fake(argv, cwd, repo, **UNCHECKED)


def story(number: int) -> list[str]:
    """The command that adds the Story of that title."""
    return ["add", "story", f"title {number}", *CRITERION]


def task(parent: str, *, checked: bool = True) -> list[str]:
    """The command that adds a Task to that work item, with a check while the development is on."""
    check = ["--check", "make test"] if checked else []
    return ["add", "task", "a task title", "--parent", parent, "--output", f"{parent}.txt", *check]


def worktree_of(started: Outcome) -> Path:
    """The path of the worktree a start printed, on its last line after `in `."""
    return Path(started.out.splitlines()[-1].rpartition(" in ")[2])


def complete_in(repo: FakeGit, worktree: Path, task_id: str, name: str) -> None:
    """Start the Task in the worktree, commit a file there and complete the Task at that commit."""
    fgraph(["start", task_id], worktree, repo)
    (worktree / name).write_text("the work of the Task\n", encoding="utf-8")
    done = repo.commit_all(worktree, f"feat: do {task_id}", name)
    fgraph(["complete", task_id, "--commit", done], worktree, repo)


@pytest.fixture
def repo(tmp_path: Path) -> FakeGit:
    """The repository of the test, its checkout of main at project."""
    return FakeGit(tmp_path / "project")


def init(repo: FakeGit, config: str | None) -> Path:
    """The checkout of main holding the config.toml given, none when config is None."""
    path = repo.checkout
    (path / ".fgraph").mkdir()
    (path / ".fgraph" / "keep").touch()
    if config is not None:
        (path / ".fgraph" / "config.toml").write_text(config, encoding="utf-8")
    repo.commit_all(path, "chore: start the record")
    return path


@pytest.fixture
def checkout(repo: FakeGit) -> Path:
    """The checkout of main under the development, S-0001 ready for review and S-0002 not."""
    path = init(repo, DEVELOPMENT_ON)
    for argv in (story(1), story(2), task("S-0001"), task("S-0002"), task("S-0002")):
        fgraph(argv, path, repo)
    first = fgraph(["start", "S-0001", "--slug", "first"], path, repo)
    second = fgraph(["start", "S-0002", "--slug", "second"], path, repo)
    complete_in(repo, worktree_of(first), "T-0001", "S-0001.txt")
    complete_in(repo, worktree_of(second), "T-0002", "S-0002.txt")
    return path


@pytest.fixture
def checkout_off(repo: FakeGit) -> Path:
    """The checkout of main without a config.toml, S-0001 started with its Task completed."""
    path = init(repo, None)
    for argv in (story(1), task("S-0001", checked=False), ["start", "S-0001"], ["start", "T-0001"]):
        fgraph(argv, path, repo)
    fgraph(["complete", "T-0001", "--commit", "abc1234"], path, repo)
    return path


class TestStatusAsText:
    @pytest.fixture
    def printed(self, checkout: Path, repo: FakeGit) -> Outcome:
        return fgraph(["status"], checkout, repo)

    def test_status_exits_with_zero(self, printed: Outcome) -> None:
        assert printed.status == 0

    def test_the_work_item_whose_tasks_are_completed_is_marked(self, printed: Outcome) -> None:
        assert READY in printed.out.splitlines()

    def test_the_work_item_with_a_task_in_backlog_is_not_marked(self, printed: Outcome) -> None:
        assert NOT_READY in printed.out.splitlines()


class TestStatusAsJson:
    @pytest.fixture
    def printed(self, checkout: Path, repo: FakeGit) -> Outcome:
        return fgraph(["status", "--format", "json"], checkout, repo)

    @pytest.fixture
    def document(self, printed: Outcome) -> dict[str, Any]:
        return json.loads(printed.out)

    def test_status_exits_with_zero(self, printed: Outcome) -> None:
        assert printed.status == 0

    def test_ready_for_review_lists_the_work_item_alone(self, document: dict[str, Any]) -> None:
        assert document["ready_for_review"] == ["S-0001"]

    def test_the_progress_of_the_first_is_read_from_its_worktree(
        self, document: dict[str, Any]
    ) -> None:
        in_progress = next(b for b in document["buckets"] if b["name"] == "in-progress")
        first = next(item for item in in_progress["items"] if item["id"] == "S-0001")
        assert first["progress"] == {"completed": 1, "total": 1}


class TestWatchOneFrame:
    @pytest.fixture
    def watched(self, checkout: Path, repo: FakeGit) -> Outcome:
        return fgraph(["watch", "--count", "1"], checkout, repo)

    def test_watch_exits_with_zero(self, watched: Outcome) -> None:
        assert watched.status == 0

    def test_the_work_item_whose_tasks_are_completed_is_marked(self, watched: Outcome) -> None:
        assert READY in watched.out.splitlines()


class TestStatusWithTheDevelopmentOff:
    @pytest.fixture
    def printed(self, checkout_off: Path, repo: FakeGit) -> Outcome:
        return fgraph(["status"], checkout_off, repo)

    def test_status_exits_with_zero(self, printed: Outcome) -> None:
        assert printed.status == 0

    def test_the_work_item_whose_tasks_are_completed_on_main_is_marked(
        self, printed: Outcome
    ) -> None:
        assert READY in printed.out.splitlines()
