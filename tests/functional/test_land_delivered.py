"""The criterion of a work item delivered: a landing gates, tags and pushes before it completes.

With the development on, a gate that passes and `[delivery]` set to push main and to tag, the
landing of a work item tags main with its version on the commit of the landing, after main is
pushed and before the write that completes; a tag the origin refuses leaves the work item merged
and not completed. Run end to end through `run` on the fake of the port of git,
tests/functional/fake_git.py, whose origin holds branches and tags of its own; the gate runs as a
shell command, and no git process is started (F-0047#1).
"""

from collections.abc import Sequence
from datetime import UTC, datetime
from pathlib import Path

import pytest

from flowgraph.cli import run_gate
from tests.functional.command import Effects, Outcome, fgraph_on_fake
from tests.functional.fake_git import TAGGED, FakeGit, Tag

pytestmark = pytest.mark.functional

LANDING: Effects = {"run_check": lambda command, directory: 0, "run_gate": run_gate}

NOW = datetime(2026, 1, 1, tzinfo=UTC)
CRITERION = ("--given", "a state", "--when", "an action", "--then", "another")
ADD_FEATURE = ["add", "feature", "a feature title", "--criterion", "a criterion"]
STORY = ["add", "story", "Raise the Stories fgraph lists", *CRITERION]
ADD_UPKEEP = ["add", "upkeep", "Keep the Stories fgraph lists", *CRITERION]
UNDER_FEATURE = ["--parent", "F-0001"]


def add_task(item: str) -> list[str]:
    """The add of a Task under the work item, with a check, as the development needs one."""
    return [
        "add",
        "task",
        "a task title",
        "--parent",
        item,
        "--output",
        "work.txt",
        "--check",
        "true",
    ]


ONE_STORY = (ADD_FEATURE, [*STORY, *UNDER_FEATURE], add_task("S-0001"), ["start", "F-0001"])
TWO_STORIES = (*ONE_STORY[:3], [*STORY, *UNDER_FEATURE], add_task("S-0002"), ["start", "F-0001"])
ALONE = (STORY, add_task("S-0001"), ["start", "S-0001"])
AN_UPKEEP = (ADD_UPKEEP, add_task("U-0001"), ["start", "U-0001"])
LAND = ["land", "S-0001", "--message", "feat: land the first Story"]
LAND_UPKEEP = ["land", "U-0001", "--message", "feat: land the first Upkeep"]
DEVELOPMENT = '[development]\nenabled = true\ngate = "test -f work.txt"\n'
FAILING_GATE = '[development]\nenabled = true\ngate = "exit 3"\n'
CLOSE = '[delivery]\npush = true\ntag = "close"\n'
FEATURE_CLOSE = '[delivery]\npush = true\ntag = "feature-close"\n'


def fgraph(argv: Sequence[str], cwd: Path, repo: FakeGit) -> Outcome:
    """Run the command in cwd on the repository of the test, with no record made."""
    return fgraph_on_fake(argv, cwd, repo, record=False, **LANDING)


@pytest.fixture
def origin(tmp_path: Path) -> FakeGit:
    """The repository of the test, its checkout of main at project; its origin comes with ready."""
    return FakeGit(tmp_path / "project")


def ready(
    tmp_path: Path,
    origin: FakeGit,
    delivery: str,
    added: Sequence[Sequence[str]],
    development: str = DEVELOPMENT,
) -> Path:
    """The checkout of main tracking the origin, the first work item started and ready to land.

    The commit that turns the development on is pushed; what is added is committed by fgraph,
    the one Task of the work item started is worked and completed in the worktree of its branch,
    and the commit that writes the delivery table into the configuration is made last, on main:
    the word of `delivery.tag` is read from it on.
    """
    repo = origin
    checkout = repo.checkout
    config = checkout / ".fgraph" / "config.toml"
    config.parent.mkdir()
    config.write_text(development, encoding="utf-8")
    repo.commit_all(checkout, "chore: turn the development on")
    repo.track("main")
    for argv in added:
        fgraph(argv, checkout, repo)
    (worktree,) = (tmp_path / "project.worktrees").iterdir()
    fgraph(["start", "T-0001"], worktree, repo)
    (worktree / "work.txt").write_text("the work of the Task\n", encoding="utf-8")
    done = repo.commit_all(worktree, "feat: do the work of the Task", "work.txt")
    fgraph(["complete", "T-0001", "--commit", done], worktree, repo)
    config.write_text(f"{development}{delivery}", encoding="utf-8")
    repo.commit_all(checkout, "chore: set the delivery", ".fgraph/config.toml")
    return checkout


def tag_by_hand(repo: FakeGit) -> None:
    """Tag main v0.1.0, annotated, as a release before the landing."""
    repo.tag("v0.1.0", "main", "release v0.1.0")


def tags_at(repo: FakeGit, revision: str) -> list[str]:
    """The tags of the repository on the commit of the revision, by name."""
    return sorted(name for name, tag in repo.tags.items() if tag.sha == repo.at(revision).sha)


class TestAStoryThatStandsAloneLanded:
    @pytest.fixture
    def checkout(self, tmp_path: Path, origin: FakeGit) -> Path:
        return ready(tmp_path, origin, CLOSE, ALONE)

    @pytest.fixture
    def landed(self, checkout: Path, origin: FakeGit) -> Outcome:
        return fgraph(LAND, checkout, origin)

    def test_land_exits_with_zero_and_says_the_four_lines(
        self, landed: Outcome, checkout: Path, origin: FakeGit
    ) -> None:
        sha = origin.at("main^").sha[:7]
        assert (landed.status, landed.out) == (
            0,
            f"landed S-0001 at {sha}\nrun: an action -> another\npushed main to origin\n"
            f"tagged v0.1.0 at {sha}\npushed v0.1.0 to origin\n",
        )

    def test_show_lists_it_completed(
        self, landed: Outcome, checkout: Path, origin: FakeGit
    ) -> None:
        assert "bucket       completed" in fgraph(["show", "S-0001"], checkout, origin).out

    def test_main_of_the_origin_is_main_of_the_checkout(
        self, landed: Outcome, checkout: Path, origin: FakeGit
    ) -> None:
        assert origin.remote().heads["main"] == origin.heads["main"]

    def test_the_origin_holds_the_tag(self, landed: Outcome, origin: FakeGit) -> None:
        assert list(origin.remote().tags) == ["v0.1.0"]

    def test_the_tag_of_the_origin_is_on_the_merge_of_the_story(
        self, landed: Outcome, checkout: Path, origin: FakeGit
    ) -> None:
        assert origin.remote().tags["v0.1.0"].sha == origin.at("main^").sha

    def test_the_tag_is_annotated_release_v0_1_0(self, landed: Outcome, origin: FakeGit) -> None:
        assert origin.remote().tags["v0.1.0"].message == "release v0.1.0"


@pytest.mark.parametrize(
    ("added", "argv", "expected"),
    [(ALONE, LAND, "v0.2.0"), (AN_UPKEEP, LAND_UPKEEP, "v0.1.1")],
    ids=["a-story", "an-upkeep"],
)
def test_the_version_follows_the_kind_of_the_work_item(
    added: Sequence[Sequence[str]],
    argv: Sequence[str],
    expected: str,
    tmp_path: Path,
    origin: FakeGit,
) -> None:
    checkout = ready(tmp_path, origin, CLOSE, added)
    tag_by_hand(origin)
    fgraph(argv, checkout, origin)
    assert tags_at(origin, "main^") == [expected]


def test_a_story_under_a_feature_that_is_not_its_last_tags_nothing(
    tmp_path: Path, origin: FakeGit
) -> None:
    checkout = ready(tmp_path, origin, CLOSE, TWO_STORIES)
    landed = fgraph(LAND, checkout, origin)
    assert (landed.status, list(origin.tags)) == (0, [])


def test_the_last_story_of_a_feature_is_tagged_at_its_close(
    tmp_path: Path, origin: FakeGit
) -> None:
    checkout = ready(tmp_path, origin, CLOSE, ONE_STORY)
    fgraph(LAND, checkout, origin)
    assert list(origin.tags) == ["v0.1.0"]


class TestTheLastStoryOfAFeatureWhoseTagTheOriginRefuses:
    @pytest.fixture
    def checkout(self, tmp_path: Path, origin: FakeGit) -> Path:
        checkout = ready(tmp_path, origin, FEATURE_CLOSE, ONE_STORY)
        origin.remote().tags["v0.1.0"] = Tag(origin.heads["main"], "", TAGGED)
        return checkout

    @pytest.fixture
    def refused(self, checkout: Path, origin: FakeGit) -> Outcome:
        return fgraph(LAND, checkout, origin)

    def test_land_exits_with_two_and_the_error_ends_naming_the_merge_and_the_way_back(
        self, refused: Outcome, checkout: Path, origin: FakeGit
    ) -> None:
        sha = origin.at("main").sha[:7]
        ending = (
            f"-- v0.1.0 is tagged at {sha}, it is not pushed"
            f" -- S-0001 is merged at {sha} and not completed -- run fgraph land S-0001 again\n"
        )
        assert (refused.status, refused.err.endswith(ending)) == (2, True)

    def test_show_lists_the_story_in_progress(
        self, refused: Outcome, checkout: Path, origin: FakeGit
    ) -> None:
        assert "bucket       in-progress" in fgraph(["show", "S-0001"], checkout, origin).out

    def test_show_lists_the_feature_in_progress(
        self, refused: Outcome, checkout: Path, origin: FakeGit
    ) -> None:
        assert "bucket       in-progress" in fgraph(["show", "F-0001"], checkout, origin).out


def test_the_tag_at_the_close_of_a_feature_is_on_the_commit_of_the_landing(
    tmp_path: Path, origin: FakeGit
) -> None:
    checkout = ready(tmp_path, origin, FEATURE_CLOSE, ONE_STORY)
    fgraph(LAND, checkout, origin)
    assert origin.tags["v0.1.0"].sha == origin.at("main^").sha


class TestAStoryWhoseGateFails:
    @pytest.fixture
    def checkout(self, tmp_path: Path, origin: FakeGit) -> Path:
        return ready(tmp_path, origin, FEATURE_CLOSE, ONE_STORY, FAILING_GATE)

    @pytest.fixture
    def before(self, checkout: Path, origin: FakeGit) -> str:
        return origin.remote().heads["main"]

    @pytest.fixture
    def refused(self, checkout: Path, before: str, origin: FakeGit) -> Outcome:
        return fgraph(LAND, checkout, origin)

    def test_land_exits_with_two(self, refused: Outcome) -> None:
        assert refused.status == 2

    def test_show_lists_the_story_in_progress(
        self, refused: Outcome, checkout: Path, origin: FakeGit
    ) -> None:
        assert "bucket       in-progress" in fgraph(["show", "S-0001"], checkout, origin).out

    def test_no_tag_is_made(self, refused: Outcome, checkout: Path, origin: FakeGit) -> None:
        assert list(origin.tags) == []

    def test_main_of_the_origin_is_where_it_was(
        self, refused: Outcome, before: str, origin: FakeGit
    ) -> None:
        assert origin.remote().heads["main"] == before
