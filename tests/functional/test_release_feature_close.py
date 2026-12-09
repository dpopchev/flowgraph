"""The criterion of a Feature closed tagged: with `delivery.tag` feature-close its close tags main.

The landing of the last work item of a started Feature completes the Feature and is followed by
the tag `fgraph release` makes; a landing that completes no Feature tags nothing, and neither
does one with `delivery.tag` none. Run end to end through `run` on the fake of the port of git,
tests/functional/fake_git.py, whose origin tracks main; no git process is started (F-0047#1).
A tag is annotated when it holds a message, and what the origin holds is what the fake was asked to
push.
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
ADD_FEATURE = ["add", "feature", "a feature title", "--criterion", "a criterion"]
STORY = ["add", "story", "Raise the Stories fgraph lists", *CRITERION]
UNDER_FEATURE = ["--parent", "F-0001"]


def add_task(story: str) -> list[str]:
    """The add of a Task under the Story, with a check, as the development needs one."""
    return [
        "add",
        "task",
        "a task title",
        "--parent",
        story,
        "--output",
        "work.txt",
        "--check",
        "true",
    ]


ONE_STORY = (ADD_FEATURE, [*STORY, *UNDER_FEATURE], add_task("S-0001"), ["start", "F-0001"])
TWO_STORIES = (*ONE_STORY[:3], [*STORY, *UNDER_FEATURE], add_task("S-0002"), ["start", "F-0001"])
ALONE = (STORY, add_task("S-0001"), ["start", "S-0001"])
LAND = ["land", "S-0001", "--message", "feat: land the first Story"]
WORKTREE = Path("project.worktrees") / "S-0001-raise-the-stories-fgraph"
DEVELOPMENT = "[development]\nenabled = true\n"
FEATURE_CLOSE = '[delivery]\ntag = "feature-close"\n'


def fgraph(argv: Sequence[str], cwd: Path, repo: FakeGit, **effects: Unpack[Effects]) -> Outcome:
    """Run the command in cwd on the repository of the test, every check passing."""
    return fgraph_on_fake(argv, cwd, repo, record=False, **{**UNCHECKED, **effects})


def ready(tmp_path: Path, delivery: str, added: Sequence[Sequence[str]]) -> FakeGit:
    """The repository whose main tracks the origin, S-0001 started and ready to land, delivery set.

    The commit that turns the development on is pushed; what is added is committed by fgraph,
    the one Task of S-0001 is worked and completed in the worktree of its branch, and the commit
    that writes the delivery table into the configuration is made last, on main.
    """
    repo = FakeGit(tmp_path / "project")
    checkout = repo.checkout
    config = checkout / ".fgraph" / "config.toml"
    config.parent.mkdir()
    config.write_text(DEVELOPMENT, encoding="utf-8")
    repo.commit_all(checkout, "chore: turn the development on")
    repo.track("main")
    for argv in added:
        fgraph(argv, checkout, repo)
    worktree = tmp_path / WORKTREE
    fgraph(["start", "T-0001"], worktree, repo)
    (worktree / "work.txt").write_text("the work of the Task\n", encoding="utf-8")
    done = repo.commit_all(worktree, "feat: do the work of the Task")
    fgraph(["complete", "T-0001", "--commit", done], worktree, repo)
    config.write_text(f"{DEVELOPMENT}{delivery}", encoding="utf-8")
    repo.commit_all(checkout, "chore: set the delivery", ".fgraph/config.toml")
    return repo


def merge_of(repo: FakeGit) -> str:
    """The sha of the commit before the head of main: the landing, ahead of the complete."""
    return repo.commits[repo.heads["main"]].parents[0]


class TestTheLastStoryOfAFeatureLandedWithDeliveryTagFeatureClose:
    @pytest.fixture
    def repo(self, tmp_path: Path) -> FakeGit:
        return ready(tmp_path, FEATURE_CLOSE, ONE_STORY)

    @pytest.fixture
    def landed(self, repo: FakeGit) -> Outcome:
        return fgraph(LAND, repo.checkout, repo)

    def test_land_exits_with_zero(self, landed: Outcome) -> None:
        assert landed.status == 0

    def test_land_names_the_tag_after_the_feature_completed(
        self, landed: Outcome, repo: FakeGit
    ) -> None:
        merge = merge_of(repo)[:7]
        assert landed.out == (
            f"landed S-0001 at {merge}\nrun: an action -> another\n"
            f"completed F-0001 at {merge}\ntagged v0.1.0 at {merge}\n"
        )

    def test_main_holds_the_next_v_tag_on_the_commit_before_its_head(
        self, landed: Outcome, repo: FakeGit
    ) -> None:
        assert [name for name, tag in repo.tags.items() if tag.sha == merge_of(repo)] == ["v0.1.0"]

    def test_the_tag_is_on_the_commit_of_the_landing_that_precedes_the_complete(
        self, landed: Outcome, repo: FakeGit
    ) -> None:
        assert repo.commits[repo.tags["v0.1.0"].sha].message == "feat: land the first Story"

    def test_the_tag_is_annotated_as_fgraph_release_makes_it(
        self, landed: Outcome, repo: FakeGit
    ) -> None:
        assert repo.tags["v0.1.0"].message == "release v0.1.0"

    def test_the_origin_holds_no_tag_as_the_push_is_off(
        self, landed: Outcome, repo: FakeGit
    ) -> None:
        assert (landed.status, list(repo.remote().tags)) == (0, [])


def test_the_close_of_a_feature_with_delivery_push_true_pushes_the_tag(tmp_path: Path) -> None:
    repo = ready(tmp_path, f"{FEATURE_CLOSE}push = true\n", ONE_STORY)
    landed = fgraph(LAND, repo.checkout, repo)
    assert (landed.status, list(repo.remote().tags)) == (0, ["v0.1.0"])


def test_a_story_landed_before_the_last_of_its_feature_tags_nothing(tmp_path: Path) -> None:
    repo = ready(tmp_path, FEATURE_CLOSE, TWO_STORIES)
    landed = fgraph(LAND, repo.checkout, repo)
    assert (landed.status, list(repo.tags)) == (0, [])


def test_a_story_that_stands_alone_landed_tags_nothing(tmp_path: Path) -> None:
    repo = ready(tmp_path, FEATURE_CLOSE, ALONE)
    landed = fgraph(LAND, repo.checkout, repo)
    assert (landed.status, list(repo.tags)) == (0, [])


def test_the_close_of_a_feature_with_delivery_tag_none_tags_nothing(tmp_path: Path) -> None:
    repo = ready(tmp_path, '[delivery]\ntag = "none"\n', ONE_STORY)
    landed = fgraph(LAND, repo.checkout, repo)
    assert (landed.status, list(repo.tags)) == (0, [])
