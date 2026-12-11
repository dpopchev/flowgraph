"""fgraph tracker drift lists the blocked tag put on or taken off a counterpart in the tracker."""

from pathlib import Path

import pytest

from flowgraph.cli import read_config
from flowgraph.tracker.port import ExternalName, Seen
from tests.functional.command import Outcome, fgraph_on_fake
from tests.functional.fake_git import FakeGit
from tests.tracker.pushed import AT, MAPPING, SETUP, FakeTracker, token_line

pytestmark = pytest.mark.command

PUSH = ["tracker", "push"]
DRIFT = ["tracker", "drift"]
BLOCK = ["block", "S-0001", "--reason", "a reason", "--waiting-on", "Ada"]
WHEN = "2026-12-11T10:00:00Z"
IN_STEP = "the record and the tracker are in step\n"


def run(argv: list[str], repo: FakeGit, tracker: FakeTracker) -> Outcome:
    """Run the command in the checkout of the fake git, the fake tracker given."""
    return fgraph_on_fake(
        argv, repo.checkout, repo, AT, load_config=read_config, open_tracker=tracker.open
    )


def now(story_tags: str) -> tuple[Seen, ...]:
    """The tracker after the push, the tags of the Story's counterpart as given."""
    return (
        Seen(ExternalName("AB#1"), "Epic", "A feature", "", "Doing", "", "Proj", "Ada", WHEN),
        Seen(ExternalName("AB#2"), "Bug", "A bug", "", "Removed", "", "Proj", "Ada", WHEN),
        Seen(
            ExternalName("AB#3"), "Issue", "A story", "", "Doing", story_tags, "Proj", "Ada", WHEN
        ),
    )


@pytest.fixture
def repo(tmp_path: Path) -> FakeGit:
    """A record with a Feature, a started Story and a removed Bug, pushed once."""
    made = FakeGit(tmp_path / "project")
    for argv in SETUP:
        run(argv, made, FakeTracker())
    (made.checkout / ".fgraph" / "config.toml").write_text(
        MAPPING + token_line(made.checkout), encoding="utf-8"
    )
    made.commit_all(made.checkout, "chore: map the tracker")
    run(PUSH, made, FakeTracker())
    return made


def test_a_blocked_tag_put_on_in_the_tracker_is_a_drift(repo: FakeGit) -> None:
    assert run(DRIFT, repo, FakeTracker(seen=now("story; blocked"))).out == (
        "S-0001\tAB#3\tblocked\tno\tyes\tAda\t2026-12-11 10:00\n"
    )


def test_a_tag_that_holds_blocked_in_part_is_no_drift(repo: FakeGit) -> None:
    assert run(DRIFT, repo, FakeTracker(seen=now("story; blocked-later"))).out == IN_STEP


def test_a_block_of_the_record_its_step_not_made_is_no_drift(repo: FakeGit) -> None:
    run(BLOCK, repo, FakeTracker())
    assert run(DRIFT, repo, FakeTracker(seen=now("story"))).out == IN_STEP


def test_a_block_of_the_record_its_tag_put_on_is_no_drift(repo: FakeGit) -> None:
    run(BLOCK, repo, FakeTracker())
    assert run(DRIFT, repo, FakeTracker(seen=now("story; blocked"))).out == IN_STEP
