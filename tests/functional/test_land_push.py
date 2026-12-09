"""The criterion of a landing pushed: with `delivery.push` true `fgraph land` pushes main.

Run end to end through `run` on the fake of the port of git, tests/functional/fake_git.py, whose
origin tracks main; no git process is started (F-0047#1). What the origin holds is what the fake
was asked to push, the real push being proved by tests/development/git/test_push_git.py.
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
ADD_STORY = ["add", "story", "Raise the Stories fgraph lists from 0 to 1", *CRITERION]
ADD_TASK = [
    *("add", "task", "a task title", "--parent", "S-0001"),
    *("--output", "work.txt", "--check", "make test"),
]
LAND = ["land", "S-0001", "--message", "feat: land the first Story"]
WORKTREE = Path("project.worktrees") / "S-0001-raise-the-stories-fgraph"
DEVELOPMENT = "[development]\nenabled = true\n"


def fgraph(argv: Sequence[str], cwd: Path, repo: FakeGit, **effects: Unpack[Effects]) -> Outcome:
    """Run the command in cwd on the repository of the test, every check passing."""
    return fgraph_on_fake(argv, cwd, repo, record=False, **{**UNCHECKED, **effects})


def ready(tmp_path: Path, delivery: str) -> FakeGit:
    """The repository whose main tracks the origin, a started Story ready to land, delivery set.

    The commit that turns the development on is pushed; the start of the Story, the work of its
    one Task, completed on its worktree branch, and the commit that writes the delivery table
    into the configuration are not.
    """
    repo = FakeGit(tmp_path / "project")
    checkout = repo.checkout
    config = checkout / ".fgraph" / "config.toml"
    config.parent.mkdir()
    config.write_text(DEVELOPMENT, encoding="utf-8")
    repo.commit_all(checkout, "chore: turn the development on")
    repo.track("main")
    for argv in (ADD_STORY, ADD_TASK, ["start", "S-0001"]):
        fgraph(argv, checkout, repo)
    worktree = tmp_path / WORKTREE
    fgraph(["start", "T-0001"], worktree, repo)
    (worktree / "work.txt").write_text("the work of the Task\n", encoding="utf-8")
    done = repo.commit_all(worktree, "feat: do the work of the Task")
    fgraph(["complete", "T-0001", "--commit", done], worktree, repo)
    config.write_text(f"{DEVELOPMENT}{delivery}", encoding="utf-8")
    repo.commit_all(checkout, "chore: set the delivery", ".fgraph/config.toml")
    return repo


class TestALandingWithDeliveryPushTrue:
    @pytest.fixture
    def repo(self, tmp_path: Path) -> FakeGit:
        return ready(tmp_path, "[delivery]\npush = true\n")

    @pytest.fixture
    def landed(self, repo: FakeGit) -> Outcome:
        return fgraph(LAND, repo.checkout, repo)

    def test_land_exits_with_zero(self, landed: Outcome) -> None:
        assert landed.status == 0

    def test_main_of_the_origin_is_at_main_of_the_checkout(
        self, landed: Outcome, repo: FakeGit
    ) -> None:
        assert repo.remote().heads["main"] == repo.heads["main"]

    def test_main_of_the_origin_holds_the_write_that_completes_the_story(
        self, landed: Outcome, repo: FakeGit
    ) -> None:
        assert repo.commits[repo.remote().heads["main"]].message == (
            "fgraph: complete S-0001 in the record"
        )

    def test_main_of_the_origin_holds_the_merge_commit_of_the_landing(
        self, landed: Outcome, repo: FakeGit
    ) -> None:
        parent = repo.commits[repo.remote().heads["main"]].parents[0]
        assert repo.commits[parent].message == "feat: land the first Story"


def test_a_landing_with_delivery_push_false_leaves_the_origin_as_it_was(tmp_path: Path) -> None:
    repo = ready(tmp_path, "[delivery]\npush = false\n")
    before = repo.remote().heads["main"]
    landed = fgraph(LAND, repo.checkout, repo)
    assert (landed.status, repo.remote().heads["main"]) == (0, before)
