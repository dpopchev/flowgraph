"""The criterion of a landing through a pull request: `fgraph land` pushes the branch, then lands.

With `[development] merge = "pull-request"` the first `fgraph land` pushes the branch of the work
item to the origin and names the command that opens its pull request, completing nothing; run
again once main holds the pull request merged, it completes the work item at the commit main is
on. Run end to end through `run` on the fake of the port of git, tests/functional/fake_git.py,
whose origin holds branches of its own and plays the host that merges the pull request; no git
process is started (F-0047#1).
"""

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

import pytest

from tests.functional.command import Effects, Outcome, fgraph_on_fake
from tests.functional.fake_git import FakeGit
from tests.tracker.landing import UNCHECKED_WARNING

pytestmark = pytest.mark.functional

UNCHECKED: Effects = {"run_check": lambda command, directory: 0}

NOW = datetime(2026, 1, 1, tzinfo=UTC)
CRITERION = ("--given", "a state", "--when", "an action", "--then", "another")
ADD_STORY = ["add", "story", "Raise the Stories fgraph lists from 0 to 1", *CRITERION]
ADD_TASK = [
    *("add", "task", "a task title", "--parent", "S-0001"),
    *("--output", "work.txt", "--check", "make test"),
]
WORKTREE = Path("project.worktrees") / "S-0001-raise-the-stories-fgraph"
DEVELOPMENT = "[development]\nenabled = true\n"
BRANCH = "wi/S-0001-raise-the-stories-fgraph"
DELETED = f"deleted {BRANCH} from origin\n"
LAND = ["land", "S-0001"]
REQUESTED = (
    f"pushed {BRANCH} to origin\n"
    f"open its pull request: gh pr create --base main --head {BRANCH}\n"
    "S-0001 is not completed: run fgraph land S-0001 again once main holds its pull request"
    " merged\n"
)


def fgraph(argv: Sequence[str], cwd: Path, repo: FakeGit) -> Outcome:
    """Run the command in cwd on the repository of the test, with no record made."""
    return fgraph_on_fake(argv, cwd, repo, record=False, **UNCHECKED)


@pytest.fixture
def origin(tmp_path: Path) -> FakeGit:
    """The repository of the test, its checkout of main at project; its origin comes with ready."""
    return FakeGit(tmp_path / "project")


def ready(tmp_path: Path, origin: FakeGit, delivery: str) -> Path:
    """The checkout of main tracking the origin, a started Story ready to land, delivery set.

    The commit that turns the development on is pushed; the start of the Story, the work of its
    one Task, completed on its worktree branch, and the commit that writes the delivery table
    into the configuration are not.
    """
    repo = origin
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
    done = repo.commit_all(worktree, "feat: do the work of the Task", "work.txt")
    fgraph(["complete", "T-0001", "--commit", done], worktree, repo)
    config.write_text(f"{DEVELOPMENT}{delivery}", encoding="utf-8")
    repo.commit_all(checkout, "chore: set the delivery", ".fgraph/config.toml")
    return checkout


@pytest.fixture
def checkout(tmp_path: Path, origin: FakeGit) -> Path:
    """The checkout ready to land through a pull request, its main pushed to the origin."""
    path = ready(tmp_path, origin, 'merge = "pull-request"\n')
    origin.track("main")
    return path


def branch_listed(repo: FakeGit) -> str:
    """The name of the branch of the work item as the checkout lists it, empty when it has none."""
    return BRANCH if BRANCH in repo.heads else ""


class TestALandingThroughAPullRequest:
    @pytest.fixture
    def before(self, checkout: Path, origin: FakeGit) -> tuple[str, str]:
        return origin.heads["main"], origin.remote().heads["main"]

    @pytest.fixture
    def requested(self, checkout: Path, before: tuple[str, str], origin: FakeGit) -> Outcome:
        return fgraph(LAND, checkout, origin)

    def test_land_pushes_the_branch_and_names_the_pull_request_to_open(
        self, requested: Outcome
    ) -> None:
        assert requested == Outcome(0, REQUESTED, "")

    def test_the_origin_holds_the_branch_at_the_commit_of_the_worktree(
        self, requested: Outcome, origin: FakeGit, tmp_path: Path
    ) -> None:
        assert origin.remote().heads[BRANCH] == origin.head(tmp_path / WORKTREE).sha

    # The facts of what stays where it was carry the exit status too, as those of
    # tests/functional/test_land_push.py do: a landing refused leaves them as well.

    def test_main_of_the_checkout_is_where_it_was_with_nothing_to_commit(
        self, requested: Outcome, checkout: Path, before: tuple[str, str], origin: FakeGit
    ) -> None:
        main = origin.heads["main"]
        assert (requested.status, main, origin.uncommitted(checkout)) == (0, before[0], [])

    def test_main_of_the_origin_is_where_it_was(
        self, requested: Outcome, origin: FakeGit, before: tuple[str, str]
    ) -> None:
        assert (requested.status, origin.remote().heads["main"]) == (0, before[1])

    def test_the_story_stays_in_progress(
        self, requested: Outcome, checkout: Path, origin: FakeGit
    ) -> None:
        assert fgraph(["show", "S-0001"], checkout, origin).out.splitlines()[1] == (
            "  bucket       in-progress"
        )

    def test_the_branch_and_its_worktree_stay(
        self, requested: Outcome, checkout: Path, tmp_path: Path, origin: FakeGit
    ) -> None:
        stays = (branch_listed(origin), (tmp_path / WORKTREE).is_dir())
        assert (requested.status, *stays) == (0, BRANCH, True)

    def test_land_run_again_before_the_merge_says_the_same(
        self, requested: Outcome, checkout: Path, origin: FakeGit
    ) -> None:
        assert fgraph(LAND, checkout, origin) == Outcome(0, REQUESTED, "")


@dataclass(frozen=True)
class Landed:
    """The second landing, once main holds the pull request merged, and the commit main is on."""

    outcome: Outcome
    at: str


class TestALandingRunAgainOnceThePullRequestIsMerged:
    @pytest.fixture
    def landed(self, checkout: Path, origin: FakeGit, tmp_path: Path) -> Landed:
        fgraph(LAND, checkout, origin)
        origin.merge_on_origin(BRANCH, "Merge pull request")
        origin.pull(checkout)
        at = origin.at("main").sha[:7]
        return Landed(fgraph(LAND, checkout, origin), at)

    def test_land_says_the_story_is_landed_at_the_commit_main_is_on(self, landed: Landed) -> None:
        said = f"landed S-0001 at {landed.at}\nrun: an action -> another\n{DELETED}"
        assert landed.outcome == Outcome(0, said, UNCHECKED_WARNING)

    def test_the_story_is_completed_at_that_commit(
        self, landed: Landed, checkout: Path, origin: FakeGit
    ) -> None:
        line = f"  S-0001  {landed.at}  Raise the Stories fgraph lists from 0 to 1"
        assert line in fgraph(["status"], checkout, origin).out.splitlines()

    def test_main_holds_the_write_that_completes_the_story(
        self, landed: Landed, checkout: Path, origin: FakeGit
    ) -> None:
        assert origin.at("main").message == "fgraph: complete S-0001 in the record"

    def test_the_branch_and_its_worktree_are_removed(
        self, landed: Landed, checkout: Path, tmp_path: Path, origin: FakeGit
    ) -> None:
        assert (branch_listed(origin), (tmp_path / WORKTREE).exists()) == ("", False)

    def test_fgraph_made_no_merge_of_its_own(
        self, landed: Landed, checkout: Path, origin: FakeGit
    ) -> None:
        assert [m for _, m in origin.subjects("main") if len(origin.at(_).parents) == 2] == [
            "Merge pull request"
        ]

    def test_land_completes_when_main_also_took_a_file_outside_the_record(
        self, checkout: Path, origin: FakeGit
    ) -> None:
        fgraph(LAND, checkout, origin)
        origin.commit_on_origin("other.txt", "another change\n", "feat: another change")
        origin.merge_on_origin(BRANCH, "Merge pull request")
        origin.pull(checkout)
        at = origin.at("main").sha[:7]
        said = f"landed S-0001 at {at}\nrun: an action -> another\n{DELETED}"
        assert fgraph(LAND, checkout, origin) == Outcome(0, said, UNCHECKED_WARNING)


def test_a_land_through_a_pull_request_with_a_message_exits_with_two_naming_the_key(
    checkout: Path, origin: FakeGit
) -> None:
    outcome = fgraph([*LAND, "--message", "feat: land"], checkout, origin)
    assert (outcome.status, outcome.err.splitlines()[-1]) == (
        2,
        "fgraph: error: S-0001 cannot land with --message:"
        " development.merge = pull-request makes no commit to word",
    )


def test_config_show_lists_the_merge_through_a_pull_request(
    checkout: Path, origin: FakeGit
) -> None:
    assert 'development.merge = "pull-request"' in fgraph(
        ["config", "show"], checkout, origin
    ).out.split("\n")
