"""The criterion of S-0189: fgraph scope PATH answers by its exit status whether the brief names it.

Run end to end through `run` on the fake of the port of git, tests/functional/fake_git.py; no git
process is started (F-0047#1). The
Task is started in the worktree of its Story, where its work is; under the trunk, in the checkout.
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
ADD_TASK = [
    *("add", "task", "a title", "--parent", "S-0001"),
    *("--output", "changed: src/named.py", "--check", "true"),
]
WORKTREE = Path("project.worktrees") / "S-0001-raise-the-stories-fgraph"
ON = "[development]\nenabled = true\n"
TRUNK = '[development]\nenabled = true\nmode = "trunk"\n'


def fgraph(argv: Sequence[str], cwd: Path, repo: FakeGit, **effects: Unpack[Effects]) -> Outcome:
    """Run the command in cwd on the repository of the test, given those effects."""
    return fgraph_on_fake(argv, cwd, repo, **effects)


@pytest.fixture
def repo(tmp_path: Path) -> FakeGit:
    """The repository of the test, its checkout of main at tmp_path / "project"."""
    return FakeGit(tmp_path / "project")


def repository(tmp_path: Path, config: str, repo: FakeGit) -> Path:
    """A git repository on main whose record holds that config.toml, committed."""
    checkout = tmp_path / "project"
    record = checkout / ".fgraph"
    record.mkdir(parents=True)
    (record / "config.toml").write_text(config, encoding="utf-8")
    repo.commit_all(checkout, "chore: configure the record")
    return checkout


def started_task(tmp_path: Path, repo: FakeGit, *, start_task: bool = True) -> Path:
    """The worktree of a started Story whose T-0001 names src/named.py, started when asked."""
    checkout = repository(tmp_path, ON, repo)
    for argv in (ADD_STORY, ADD_TASK, ["start", "S-0001"]):
        fgraph(argv, checkout, repo)
    worktree = tmp_path / WORKTREE
    if start_task:
        fgraph(["start", "T-0001"], worktree, repo)
    return worktree


def trunk_task(tmp_path: Path, repo: FakeGit) -> Path:
    """The checkout of a trunk record with S-0001 and its T-0001 started in it."""
    checkout = repository(tmp_path, TRUNK, repo)
    for argv in (ADD_STORY, ADD_TASK, ["start", "S-0001"], ["start", "T-0001"]):
        fgraph(argv, checkout, repo)
    return checkout


def scope(cwd: Path, path: str | Path, repo: FakeGit) -> Outcome:
    """The outcome of fgraph scope with the path as typed, run in cwd."""
    return fgraph(["scope", str(path)], cwd, repo)


class TestAPathAskedInTheWorktreeOfAStartedTask:
    @pytest.fixture
    def worktree(self, tmp_path: Path, repo: FakeGit) -> Path:
        return started_task(tmp_path, repo)

    def test_a_path_the_task_names_is_in_and_says_nothing(
        self, worktree: Path, repo: FakeGit
    ) -> None:
        assert scope(worktree, "src/named.py", repo) == Outcome(0, "", "")

    def test_a_path_the_task_does_not_name_is_out_with_one_line(
        self, worktree: Path, repo: FakeGit
    ) -> None:
        said = "fgraph: other.txt is out of the brief: T-0001 of S-0001 does not name it\n"
        assert scope(worktree, "other.txt", repo) == Outcome(1, "", said)

    def test_run_on_main_the_absolute_path_of_a_named_file_of_the_worktree_is_in(
        self, worktree: Path, tmp_path: Path, repo: FakeGit
    ) -> None:
        assert scope(tmp_path / "project", worktree / "src/named.py", repo).status == 0

    def test_run_on_main_the_absolute_path_of_another_file_of_the_worktree_is_out(
        self, worktree: Path, tmp_path: Path, repo: FakeGit
    ) -> None:
        assert scope(tmp_path / "project", worktree / "other.txt", repo).status == 1

    def test_a_path_git_ignores_is_in(self, worktree: Path, repo: FakeGit) -> None:
        (worktree / ".gitignore").write_text("local/\n", encoding="utf-8")
        repo.ignore("local/")
        assert scope(worktree, "local/notes.txt", repo).status == 0

    def test_a_path_outside_the_repository_is_out(
        self, worktree: Path, tmp_path: Path, repo: FakeGit
    ) -> None:
        outside = scope(worktree, tmp_path / "outside.txt", repo)
        ending = " is out of the brief: it is in no work tree of the repository\n"
        assert (outside.status, outside.err.endswith(ending)) == (1, True)

    def test_it_writes_nothing(self, worktree: Path, repo: FakeGit) -> None:
        before = (repo.head(worktree).sha, "\n".join(repo.uncommitted(worktree)))
        scope(worktree, "other.txt", repo)
        assert (
            repo.head(worktree).sha,
            "\n".join(repo.uncommitted(worktree)),
        ) == before


def test_a_work_item_with_no_started_task_puts_every_path_out(
    tmp_path: Path, repo: FakeGit
) -> None:
    worktree = started_task(tmp_path, repo, start_task=False)
    said = "fgraph: src/named.py is out of the brief: S-0001 has no started Task\n"
    assert scope(worktree, "src/named.py", repo) == Outcome(1, "", said)


def test_a_path_of_the_checkout_of_main_is_out_under_the_branch_mode(
    tmp_path: Path, repo: FakeGit
) -> None:
    started_task(tmp_path, repo)
    said = (
        "fgraph: src/named.py is out of the brief: it is in the worktree of no started work item\n"
    )
    assert scope(tmp_path / "project", "src/named.py", repo) == Outcome(1, "", said)


def test_under_the_trunk_a_path_the_started_task_names_is_in(tmp_path: Path, repo: FakeGit) -> None:
    assert scope(trunk_task(tmp_path, repo), "src/named.py", repo).status == 0


def test_under_the_trunk_a_path_no_started_task_names_is_out(tmp_path: Path, repo: FakeGit) -> None:
    said = "fgraph: other.txt is out of the brief: no started Task names it\n"
    assert scope(trunk_task(tmp_path, repo), "other.txt", repo) == Outcome(1, "", said)
