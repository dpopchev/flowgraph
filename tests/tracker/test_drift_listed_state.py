"""A counterpart in a state its bucket lists is in step: fgraph tracker drift prints no line for it
and the push after it leaves it as it is; a state of another bucket, or none a key maps, drifts."""

from dataclasses import replace
from pathlib import Path

import pytest

from flowgraph.cli import read_config
from flowgraph.record.tracker import Tracker
from flowgraph.tracker.drift import Drift, DriftRow, drifts_of
from flowgraph.tracker.port import ExternalName, Seen
from tests.functional.command import Outcome, fgraph_on_fake
from tests.functional.fake_git import FakeGit
from tests.tracker.pushed import AT, MAPPING, SETUP, FakeTracker, Guarding, token_line
from tests.tracker.test_drift import TRACKER

pytestmark = pytest.mark.command

PUSH = ["tracker", "push"]
DRIFT = ["tracker", "drift"]
WHEN = "2026-12-11T10:00:00Z"
IN_STEP = "the record and the tracker are in step\n"
ALSO = '"state-in-progress-also" = "In Review"\n'
LAST = {"AB#7": {"title": "A story", "state": "Doing"}}


def seen(name: str, title: str, state: str, tags: str = "") -> Seen:
    """What the tracker holds of a counterpart, last changed by Ada."""
    return Seen(ExternalName(name), "Issue", title, "", state, tags, "Proj", "Ada", WHEN)


def now(story: str) -> tuple[Seen, ...]:
    """The tracker after the push, the Story in the state given."""
    return (
        seen("AB#1", "A feature", "Doing"),
        seen("AB#2", "A bug", "Removed"),
        seen("AB#3", "A story", story, "story"),
    )


def run(argv: list[str], repo: FakeGit, tracker: FakeTracker) -> Outcome:
    """Run the command in the checkout of the fake git, the fake tracker given."""
    return fgraph_on_fake(
        argv, repo.checkout, repo, AT, load_config=read_config, open_tracker=tracker.open
    )


@pytest.fixture
def repo(tmp_path: Path) -> FakeGit:
    """A record with a Feature, a started Story and a removed Bug, In Review listed as in
    progress, pushed once."""
    made = FakeGit(tmp_path / "project")
    for argv in SETUP:
        run(argv, made, FakeTracker())
    (made.checkout / ".fgraph" / "config.toml").write_text(
        MAPPING + ALSO + token_line(made.checkout), encoding="utf-8"
    )
    made.commit_all(made.checkout, "chore: map the tracker")
    run(PUSH, made, FakeTracker())
    return made


def test_the_drift_of_a_counterpart_moved_to_a_listed_state_says_they_are_in_step(
    repo: FakeGit,
) -> None:
    done = run(DRIFT, repo, FakeTracker(seen=now("In Review")))
    assert (done.status, done.out) == (0, IN_STEP)


def test_a_push_after_it_leaves_the_counterpart_in_the_listed_state_and_says_nothing(
    repo: FakeGit,
) -> None:
    tracker = Guarding(seen=now("In Review"))
    tracker.held["AB#3"] = ("In Review", frozenset({"story"}))
    pushed = run(PUSH, repo, tracker)
    assert (pushed.status, pushed.err, tracker.held["AB#3"][0]) == (0, "", "In Review")


def test_the_drift_after_that_push_still_says_they_are_in_step(repo: FakeGit) -> None:
    tracker = Guarding(seen=now("In Review"))
    tracker.held["AB#3"] = ("In Review", frozenset({"story"}))
    run(PUSH, repo, tracker)
    assert run(DRIFT, repo, tracker).out == IN_STEP


@pytest.mark.parametrize("state", ["Resolved", "To Do", "Done"])
def test_a_counterpart_moved_to_another_bucket_or_a_state_no_key_maps_is_a_drift(
    repo: FakeGit, state: str
) -> None:
    done = run(DRIFT, repo, FakeTracker(seen=now(state)))
    assert done.out == f"S-0001\tAB#3\tstate\tDoing\t{state}\tAda\t2026-12-11 10:00\n"


def test_a_counterpart_moved_on_from_a_listed_state_to_an_unmapped_one_is_a_drift(
    repo: FakeGit,
) -> None:
    run(DRIFT, repo, FakeTracker(seen=now("In Review")))
    done = run(DRIFT, repo, FakeTracker(seen=now("Resolved")))
    assert done.out == "S-0001\tAB#3\tstate\tDoing\tResolved\tAda\t2026-12-11 10:00\n"


# The pure drift of one counterpart, completed and removed both named Done, as 0.69.0 allowed.
BOTH = replace(TRACKER, states={**TRACKER.states, "removed": "Done"})


def drifted(bucket: str, state: str, tracker: Tracker = BOTH) -> list[tuple[str, str, str]]:
    """The state drifts of a row in the bucket whose counterpart is in the state."""
    row = DriftRow("S-0001", "AB#7", "A story", "", bucket)
    found = drifts_of([row], LAST, [replace_state(state)], tracker)
    return [(each.field, each.record, each.tracker) for each in found if isinstance(each, Drift)]


def replace_state(state: str) -> Seen:
    """The counterpart AB#7 in the state, its title and tags as the push left them."""
    return Seen(ExternalName("AB#7"), "Issue", "A story", "", state, "story", "Proj", "Ada", WHEN)


def test_a_removed_item_whose_counterpart_is_done_is_in_step() -> None:
    assert drifted("removed", "Done") == []


def test_a_completed_item_whose_counterpart_is_done_is_in_step() -> None:
    assert drifted("completed", "Done") == []


def test_an_open_item_whose_counterpart_is_done_is_a_state_drift_as_before() -> None:
    assert drifted("in-progress", "Done") == [("state", "Doing", "Done")]


# In Review listed as in progress, Closed as completed.
LISTED = replace(
    TRACKER, states_also={"in-progress": ("In Review",), "completed": ("Closed",), "removed": ()}
)


def test_a_completed_item_whose_counterpart_was_moved_to_a_listed_state_is_in_step() -> None:
    assert drifted("completed", "In Review", LISTED) == []


def test_an_item_in_progress_whose_counterpart_is_in_a_list_of_the_bucket_after_it_drifts() -> None:
    assert drifted("in-progress", "Closed", LISTED) == [("state", "Doing", "Closed")]


def test_a_completed_item_whose_counterpart_is_in_the_list_of_its_bucket_is_in_step() -> None:
    assert drifted("completed", "Closed", LISTED) == []
