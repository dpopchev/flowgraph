"""The criterion of S-0141: fgraph watch and fgraph status list the same record in every worktree.

On main the frame is live: both started work items are InProgress with their Task being worked,
and the work item added on main after both starts is in Backlog. The same two commands run in the
worktree of each started work item write that same frame; the eight tests that check it in a
worktree are parametrized over both started work items. Run end to end through `run` on the fake
of the port of git, tests/functional/fake_git.py; no git process is started (F-0047#1).
"""

from collections.abc import Callable
from datetime import UTC, datetime
from pathlib import Path

import pytest

from tests.functional.command import Outcome, fgraph_on_fake
from tests.functional.fake_git import FakeGit

pytestmark = pytest.mark.functional

NOW = datetime(2026, 1, 1, tzinfo=UTC)
CRITERION = ("--given", "a state", "--when", "an action", "--then", "another")
DEVELOPMENT_ON = "[development]\nenabled = true\n"
FIRST = Path("project.worktrees") / "S-0001-title-1"
SECOND = Path("project.worktrees") / "S-0002-title-2"
WORKTREES = [FIRST, SECOND]
FRAME = (
    "Backlog (1)\n"
    "  S-0003  [1 T]  title 3\n"
    "In Progress (2)\n"
    "  S-0001  0/1 T  title 1\n"
    "    => T-0001  a task title\n"
    "  S-0002  0/1 T  title 2\n"
    "    => T-0002  a task title\n"
    "Completed (0)\n"
)


def head(checkout: Path) -> str:
    """The head watch draws above FRAME: none of the three completed, at NOW, the record of main."""
    return f"0/3 W  2026-01-01 00:00:00+00:00\nrecord: {checkout / '.fgraph'}\n"


def story(number: int) -> list[str]:
    """The command that adds the Story of that title."""
    return ["add", "story", f"title {number}", *CRITERION]


def task(parent: str) -> list[str]:
    """The command that adds a Task with a check to that work item."""
    return [
        "add",
        "task",
        "a task title",
        "--parent",
        parent,
        "--output",
        "an output",
        "--check",
        "make test",
    ]


@pytest.fixture
def repo(tmp_path: Path) -> FakeGit:
    """The repository of the test, its checkout of main at project."""
    return FakeGit(tmp_path / "project")


@pytest.fixture
def fgraph(repo: FakeGit) -> Callable[..., Outcome]:
    """Run a command in a folder on the repository of the test."""
    return lambda argv, cwd: fgraph_on_fake(argv, cwd, repo)


@pytest.fixture
def checkout(repo: FakeGit, tmp_path: Path, fgraph: Callable[..., Outcome]) -> Path:
    """The checkout of main, with S-0001 and S-0002 started in their worktrees and S-0003 added."""
    path = repo.checkout
    (path / ".fgraph").mkdir()
    (path / ".fgraph" / "config.toml").write_text(DEVELOPMENT_ON, encoding="utf-8")
    repo.commit_all(path, "chore: turn the development on")
    for argv in (
        story(1),
        story(2),
        task("S-0001"),
        task("S-0002"),
        ["start", "S-0001"],
        ["start", "S-0002"],
    ):
        fgraph(argv, path)
    fgraph(["start", "T-0001"], tmp_path / FIRST)
    fgraph(["start", "T-0002"], tmp_path / SECOND)
    fgraph(story(3), path)
    fgraph(task("S-0003"), path)
    return path


@pytest.fixture
def limited(checkout: Path, fgraph: Callable[..., Outcome]) -> Path:
    """The checkout of main with development.parallel set to 2."""
    fgraph(["config", "set", "development.parallel", "2"], checkout)
    return checkout


class TestGuardsThatPassToday:
    def test_watch_on_main_draws_the_frame(
        self, checkout: Path, fgraph: Callable[..., Outcome]
    ) -> None:
        assert fgraph(["watch", "--count", "1"], checkout).out == head(checkout) + FRAME

    def test_status_on_main_prints_the_frame(
        self, checkout: Path, fgraph: Callable[..., Outcome]
    ) -> None:
        assert fgraph(["status"], checkout).out == FRAME

    def test_under_parallel_two_main_lists_the_one_added_after_unmarked(
        self, limited: Path, fgraph: Callable[..., Outcome]
    ) -> None:
        assert "  S-0003  [1 T]  title 3" in fgraph(["status"], limited).out.splitlines()

    def test_with_no_work_tree_on_main_a_worktree_lists_its_own_record(
        self, checkout: Path, tmp_path: Path, repo: FakeGit, fgraph: Callable[..., Outcome]
    ) -> None:
        repo.switch(checkout, "elsewhere")
        assert "  S-0002  [1 T]  title 2" in fgraph(["status"], tmp_path / FIRST).out.splitlines()

    def test_show_in_a_worktree_reads_the_record_of_that_worktree(
        self, checkout: Path, tmp_path: Path, fgraph: Callable[..., Outcome]
    ) -> None:
        shown = fgraph(["show", "S-0002"], tmp_path / FIRST).out.splitlines()
        assert shown[1].split() == ["bucket", "backlog"]


@pytest.mark.parametrize("worktree", WORKTREES, ids=["of-S-0001", "of-S-0002"])
class TestWorktreesListTheRecordOfMain:
    def test_watch_in_a_worktree_draws_the_frame_main_draws(
        self, checkout: Path, tmp_path: Path, worktree: Path, fgraph: Callable[..., Outcome]
    ) -> None:
        assert fgraph(["watch", "--count", "1"], tmp_path / worktree).out == head(checkout) + FRAME

    def test_status_in_a_worktree_prints_the_frame_main_prints(
        self, checkout: Path, tmp_path: Path, worktree: Path, fgraph: Callable[..., Outcome]
    ) -> None:
        assert fgraph(["status"], tmp_path / worktree).out == FRAME

    def test_status_as_json_in_a_worktree_prints_the_bytes_main_prints(
        self, checkout: Path, tmp_path: Path, worktree: Path, fgraph: Callable[..., Outcome]
    ) -> None:
        assert (
            fgraph(["status", "--format", "json"], tmp_path / worktree).out
            == fgraph(["status", "--format", "json"], checkout).out
        )

    def test_under_parallel_two_a_worktree_lists_the_one_added_after_unmarked(
        self, limited: Path, tmp_path: Path, worktree: Path, fgraph: Callable[..., Outcome]
    ) -> None:
        assert (
            "  S-0003  [1 T]  title 3" in fgraph(["status"], tmp_path / worktree).out.splitlines()
        )


def test_a_watch_marks_the_task_started_in_a_worktree_made_after_its_first_frame(
    checkout: Path, tmp_path: Path, repo: FakeGit, fgraph: Callable[..., Outcome]
) -> None:
    fgraph(story(4), checkout)
    fgraph(task("S-0004"), checkout)

    def start_in_between(seconds: float) -> None:
        fgraph(["start", "S-0004"], checkout)
        fgraph(["start", "T-0004"], tmp_path / "project.worktrees" / "S-0004-title-4")

    watched = fgraph_on_fake(
        ["watch", "--count", "2", "-n", "1"], checkout, repo, wait=start_in_between
    )
    shown = watched.out
    assert "    => T-0004  a task title" in shown.splitlines()


def test_a_watch_lists_the_backlog_at_the_count_set_after_its_first_frame(
    checkout: Path, repo: FakeGit, fgraph: Callable[..., Outcome]
) -> None:
    for number in (4, 5, 6):
        fgraph(story(number), checkout)
    fgraph(["config", "set", "status.backlog", "1"], checkout)

    def widen_in_between(seconds: float) -> None:
        fgraph(["config", "set", "status.backlog", "3"], checkout)

    watched = fgraph_on_fake(
        ["watch", "--count", "2", "-n", "1"], checkout, repo, wait=widen_in_between
    )
    first, second = watched.out.split("record: ")[1:]
    assert "  S-0005  []  title 5" not in first.splitlines()
    assert "  S-0005  []  title 5" in second.splitlines()
    assert "  ... 1 more" in second.splitlines()


def test_a_watch_ends_with_2_when_the_configuration_breaks_after_its_first_frame(
    checkout: Path, repo: FakeGit
) -> None:
    def break_in_between(seconds: float) -> None:
        (checkout / ".fgraph" / "config.toml").write_text("[status\n", encoding="utf-8")

    watched = fgraph_on_fake(
        ["watch", "--count", "3", "-n", "1"], checkout, repo, wait=break_in_between
    )
    assert watched.status == 2
    assert watched.out == head(checkout) + FRAME
    assert "config.toml" in watched.err
