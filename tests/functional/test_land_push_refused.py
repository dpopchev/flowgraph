"""The criterion of a push refused: the work item stays started and merged, and a land takes it up.

Run end to end through `run` on the fake of the port of git, tests/functional/fake_git.py, whose
origin tracks main and refuses a push while `refusing` is set; no git process is started
(F-0047#1). Git's own wording of a refusal is not asserted: the fake raises its own GitError.
"""

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import UTC, datetime
from fnmatch import fnmatch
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
LAND_UNWORDED = ["land", "S-0001"]
BRANCHES = "wi/S-0001-*"
WORKTREE = Path("project.worktrees") / "S-0001-raise-the-stories-fgraph"
DEVELOPMENT = "[development]\nenabled = true\n"
PUSH = "[delivery]\npush = true\n"
WAYS = [
    ('[development]\nenabled = true\nmerge = "merge-commit"\n', LAND),
    ('[development]\nenabled = true\nmerge = "squash"\n', LAND),
    ('[development]\nenabled = true\nmerge = "fast-forward"\n', LAND_UNWORDED),
]
WAY_IDS = ["merge-commit", "squash", "fast-forward"]


def fgraph(argv: Sequence[str], cwd: Path, repo: FakeGit, **effects: Unpack[Effects]) -> Outcome:
    """Run the command in cwd on the repository of the test, every check passing."""
    return fgraph_on_fake(argv, cwd, repo, record=False, **{**UNCHECKED, **effects})


def branches(repo: FakeGit) -> list[str]:
    """The branches of the Story S-0001 the repository holds."""
    return sorted(name for name in repo.heads if fnmatch(name, BRANCHES))


def ready(tmp_path: Path, delivery: str, development: str = DEVELOPMENT) -> FakeGit:
    """The repository whose main tracks the origin, a started Story ready to land.

    The configuration, the development table and the delivery table, is committed and pushed
    before the Story starts, so main holds no commit its branch lacks and a fast-forward lands.
    The work of its one Task is committed on the worktree branch and the Task completed there.
    """
    repo = FakeGit(tmp_path / "project")
    checkout = repo.checkout
    config = checkout / ".fgraph" / "config.toml"
    config.parent.mkdir()
    config.write_text(f"{development}{delivery}", encoding="utf-8")
    repo.commit_all(checkout, "chore: set the configuration")
    repo.track("main")
    for argv in (ADD_STORY, ADD_TASK, ["start", "S-0001"]):
        fgraph(argv, checkout, repo)
    worktree = tmp_path / WORKTREE
    fgraph(["start", "T-0001"], worktree, repo)
    (worktree / "work.txt").write_text("the work of the Task\n", encoding="utf-8")
    done = repo.commit_all(worktree, "feat: do the work of the Task")
    fgraph(["complete", "T-0001", "--commit", done], worktree, repo)
    return repo


@dataclass(frozen=True)
class Refused:
    """A landing whose push the origin refused: the repository, the land and the sha main is on."""

    repo: FakeGit
    land: Outcome
    sha: str


def refused_land(tmp_path: Path, development: str, argv: Sequence[str]) -> Refused:
    """Land the Story while the origin refuses a push."""
    repo = ready(tmp_path, PUSH, development)
    repo.refusing = True
    landed = fgraph(argv, repo.checkout, repo)
    return Refused(repo, landed, repo.heads["main"][:7])


def taken_up(tmp_path: Path, development: str, argv: Sequence[str]) -> Refused:
    """The land run again once the origin takes the push; the sha is that of the first."""
    refused = refused_land(tmp_path, development, argv)
    refused.repo.refusing = False
    return Refused(refused.repo, fgraph(argv, refused.repo.checkout, refused.repo), refused.sha)


class TestALandingWhosePushIsRefused:
    @pytest.fixture
    def refused(self, tmp_path: Path) -> Refused:
        return refused_land(tmp_path, DEVELOPMENT, LAND)

    def test_show_lists_the_story_under_in_progress(self, refused: Refused) -> None:
        shown = fgraph(["show", "S-0001"], refused.repo.checkout, refused.repo).out
        assert "bucket       in-progress" in shown

    def test_main_is_on_the_merge_with_no_commit_of_the_record_after_it(
        self, refused: Refused
    ) -> None:
        assert refused.repo.head(refused.repo.checkout).message == "feat: land the first Story"

    def test_the_branch_stands(self, refused: Refused) -> None:
        assert branches(refused.repo) != []

    def test_land_exits_with_two_and_the_error_ends_naming_the_merge_and_the_way_back(
        self, refused: Refused
    ) -> None:
        said = f"-- main is not pushed -- S-0001 is merged at {refused.sha} and not completed"
        ending = f"{said} -- run fgraph land S-0001 again\n"
        assert (refused.land.status, refused.land.err.endswith(ending)) == (2, True)


class TestTheLandingTakenUpOnceTheOriginIsBack:
    @pytest.fixture
    def again(self, tmp_path: Path) -> Refused:
        return taken_up(tmp_path, DEVELOPMENT, LAND)

    def test_land_exits_with_zero_saying_it_landed_and_pushed(self, again: Refused) -> None:
        assert (again.land.status, again.land.out) == (
            0,
            f"landed S-0001 at {again.sha}\nrun: an action -> another\npushed main to origin\n",
        )

    def test_land_exits_with_zero_and_show_lists_the_story_under_completed(
        self, again: Refused
    ) -> None:
        shown = fgraph(["show", "S-0001"], again.repo.checkout, again.repo).out
        assert (again.land.status, "bucket       completed" in shown) == (0, True)

    def test_main_of_the_origin_is_main_of_the_checkout(self, again: Refused) -> None:
        assert again.repo.remote().heads["main"] == again.repo.heads["main"]

    def test_main_of_the_origin_holds_the_write_that_completes_the_story(
        self, again: Refused
    ) -> None:
        assert again.repo.commits[again.repo.remote().heads["main"]].message == (
            "fgraph: complete S-0001 in the record"
        )

    def test_land_exits_with_zero_and_no_branch_of_the_story_is_left(self, again: Refused) -> None:
        assert (again.land.status, branches(again.repo)) == (0, [])


@pytest.mark.parametrize(("development", "argv"), WAYS, ids=WAY_IDS)
def test_a_landing_taken_up_completes_by_each_way(
    development: str, argv: list[str], tmp_path: Path
) -> None:
    again = taken_up(tmp_path, development, argv)
    assert (again.land.status, again.land.out) == (
        0,
        f"landed S-0001 at {again.sha}\nrun: an action -> another\npushed main to origin\n",
    )


class TestAStoryWhoseBranchIsMergedByHand:
    @pytest.fixture
    def landed(self, tmp_path: Path) -> Refused:
        repo = ready(tmp_path, "")
        repo.merge_branch(repo.checkout, branches(repo)[0], "feat: merge by hand")
        sha = repo.heads["main"][:7]
        return Refused(repo, fgraph(LAND, repo.checkout, repo), sha)

    def test_land_exits_with_zero_at_the_commit_main_is_on(self, landed: Refused) -> None:
        out = f"landed S-0001 at {landed.sha}\nrun: an action -> another\n"
        assert (landed.land.status, landed.land.out) == (0, out)

    def test_show_lists_the_story_under_completed(self, landed: Refused) -> None:
        shown = fgraph(["show", "S-0001"], landed.repo.checkout, landed.repo).out
        assert "bucket       completed" in shown
