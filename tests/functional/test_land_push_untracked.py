"""The expected of B-0023: a landing refused before main moves while main tracks no remote.

Run end to end through `run` on the fake of the port of git, tests/functional/fake_git.py; no git
process is started (F-0047#1). The red tests fail until B-0023 lands; the guards pass today and
after.
"""

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import UTC, datetime
from fnmatch import fnmatch
from pathlib import Path
from typing import Unpack

import pytest

from tests.functional.command import Effects, Outcome, fgraph_on_fake
from tests.functional.fake_git import FakeGit, Origin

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
REFUSAL = (
    "fgraph: error: S-0001 cannot land: main tracks no branch of a remote to push to -- "
    "run git push --set-upstream <remote> main, or fgraph config set delivery.push false"
)


@dataclass(frozen=True)
class Refused:
    """A land of a main that tracks no branch: its repository, its land and main's sha before."""

    repo: FakeGit
    land: Outcome
    before: str


def fgraph(argv: Sequence[str], cwd: Path, repo: FakeGit, **effects: Unpack[Effects]) -> Outcome:
    """Run the command in cwd on the repository of the test, every check passing."""
    return fgraph_on_fake(argv, cwd, repo, record=False, **{**UNCHECKED, **effects})


def branches(repo: FakeGit) -> list[str]:
    """The branches of the Story S-0001 the repository holds."""
    return sorted(name for name in repo.heads if fnmatch(name, BRANCHES))


def started(tmp_path: Path, development: str = DEVELOPMENT, delivery: str = PUSH) -> FakeGit:
    """The repository whose main has no remote, a started Story ready to land.

    The configuration is committed before the Story starts, so main holds no commit its branch
    lacks and a fast-forward lands. The work of its one Task is committed on the worktree branch
    and the Task completed there.
    """
    repo = FakeGit(tmp_path / "project")
    checkout = repo.checkout
    config = checkout / ".fgraph" / "config.toml"
    config.parent.mkdir()
    config.write_text(f"{development}{delivery}", encoding="utf-8")
    repo.commit_all(checkout, "chore: set the configuration")
    for argv in (ADD_STORY, ADD_TASK, ["start", "S-0001"]):
        fgraph(argv, checkout, repo)
    worktree = tmp_path / WORKTREE
    fgraph(["start", "T-0001"], worktree, repo)
    (worktree / "work.txt").write_text("the work of the Task\n", encoding="utf-8")
    done = repo.commit_all(worktree, "feat: do the work of the Task")
    fgraph(["complete", "T-0001", "--commit", done], worktree, repo)
    return repo


def land_untracked(
    tmp_path: Path, development: str = DEVELOPMENT, argv: Sequence[str] = LAND
) -> Refused:
    """Land the started Story on a main that tracks no branch, with the sha main is on before it."""
    repo = started(tmp_path, development)
    before = repo.heads["main"]
    return Refused(repo, fgraph(argv, repo.checkout, repo), before)


class TestALandingWhoseMainTracksNoRemote:
    @pytest.fixture
    def refused(self, tmp_path: Path) -> Refused:
        return land_untracked(tmp_path)

    def test_land_exits_with_two_and_its_last_line_names_the_missing_upstream(
        self, refused: Refused
    ) -> None:
        assert (refused.land.status, refused.land.err.splitlines()[-1:]) == (2, [REFUSAL])

    def test_show_lists_the_story_under_in_progress(self, refused: Refused) -> None:
        shown = fgraph(["show", "S-0001"], refused.repo.checkout, refused.repo).out
        assert "bucket       in-progress" in shown

    def test_the_branch_of_the_story_stands(self, refused: Refused) -> None:
        assert branches(refused.repo) != []

    def test_the_worktree_of_the_story_stands(self, tmp_path: Path, refused: Refused) -> None:
        assert (tmp_path / WORKTREE).is_dir()


@pytest.mark.parametrize(("development", "argv"), WAYS, ids=WAY_IDS)
def test_main_is_where_it_was_by_each_way(
    development: str, argv: list[str], tmp_path: Path
) -> None:
    refused = land_untracked(tmp_path, development, argv)
    assert (refused.land.status, refused.repo.heads["main"]) == (2, refused.before)


def test_a_remote_main_does_not_track_is_refused_the_same(tmp_path: Path) -> None:
    repo = started(tmp_path)
    repo.origin = Origin()
    landed = fgraph(LAND, repo.checkout, repo)
    assert (landed.status, landed.err.splitlines()[-1:]) == (2, [REFUSAL])


def test_the_same_repository_with_push_off_lands(tmp_path: Path) -> None:
    repo = started(tmp_path, delivery="[delivery]\npush = false\n")
    landed = fgraph(LAND, repo.checkout, repo)
    sha = repo.commits[repo.heads["main"]].parents[0][:7]
    out = f"landed S-0001 at {sha}\nrun: an action -> another\n"
    assert (landed.status, landed.out) == (0, out)


def test_the_land_run_again_once_main_tracks_origin_lands_and_pushes(tmp_path: Path) -> None:
    repo = started(tmp_path)
    fgraph(LAND, repo.checkout, repo)
    repo.track("main")
    again = fgraph(LAND, repo.checkout, repo)
    sha = repo.commits[repo.heads["main"]].parents[0][:7]
    out = f"landed S-0001 at {sha}\nrun: an action -> another\npushed main to origin\n"
    assert (again.status, again.out) == (0, out)
