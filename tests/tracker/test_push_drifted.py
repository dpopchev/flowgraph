"""A push leaves a counterpart changed in the tracker as it is, and says so."""

from dataclasses import dataclass
from pathlib import Path

import pytest

from flowgraph.cli import read_config
from flowgraph.tracker.port import Step
from tests.functional.command import Outcome, fgraph_on_fake
from tests.functional.fake_git import FakeGit
from tests.tracker.pushed import AT, MAPPING, SETUP, FakeTracker, token_line

pytestmark = pytest.mark.command

PUSH = ["tracker", "push"]
STORY = "AB#3"


@dataclass
class Guarding(FakeTracker):
    """A tracker that honours Step.accepted: a counterpart it holds in a state neither the
    step's nor an accepted one is left as it is, its state returned."""

    def step(self, each: Step) -> str | None:  # pyright: ignore[reportIncompatibleMethodOverride]
        """Leave a held counterpart in an unaccepted state; step any other."""
        held = self.held.get(each.name)
        if each.accepted and held and held[0] not in (each.state, *each.accepted):
            return held[0]
        super().step(each)
        return None


def run(argv: list[str], repo: FakeGit, tracker: FakeTracker) -> Outcome:
    """Run the command in the checkout of the fake git, the tracker given."""
    return fgraph_on_fake(
        argv, repo.checkout, repo, AT, load_config=read_config, open_tracker=tracker.open
    )


@pytest.fixture
def repo(tmp_path: Path) -> FakeGit:
    """A record with a Feature, a started Story and a removed Bug, the mapping set, not pushed."""
    made = FakeGit(tmp_path / "project")
    for argv in SETUP:
        run(argv, made, FakeTracker())
    (made.checkout / ".fgraph" / "config.toml").write_text(
        MAPPING + token_line(made.checkout), encoding="utf-8"
    )
    made.commit_all(made.checkout, "chore: map the tracker")
    return made


def test_a_push_leaves_a_counterpart_removed_in_the_tracker_as_it_is(repo: FakeGit) -> None:
    tracker = Guarding()
    run(PUSH, repo, tracker)
    tracker.held[STORY] = ("Removed", frozenset({"story"}))
    done = run(PUSH, repo, tracker)
    assert (done.status, done.err, tracker.held[STORY][0]) == (
        0,
        "[WARN] S-0001 AB#3 left as it is: it is Removed in the tracker, "
        "the record implies Doing -- fgraph tracker pull resolves it\n",
        "Removed",
    )


def test_a_push_still_steps_a_counterpart_in_the_state_last_written(repo: FakeGit) -> None:
    tracker = Guarding()
    run(PUSH, repo, tracker)
    run(["remove", "S-0001", "--reason", "not wanted"], repo, FakeTracker())
    run(PUSH, repo, tracker)
    assert tracker.held[STORY][0] == "Removed"


def test_a_move_leaves_a_counterpart_removed_in_the_tracker_as_it_is(repo: FakeGit) -> None:
    tracker = Guarding()
    run(PUSH, repo, tracker)
    tracker.held[STORY] = ("Removed", frozenset({"story"}))
    done = run(["block", "S-0001", "--reason", "stuck", "--waiting-on", "me"], repo, tracker)
    assert (done.status, done.err, tracker.held[STORY][0]) == (
        0,
        "[WARN] S-0001 AB#3 left as it is: it is Removed in the tracker, "
        "the record implies Doing -- fgraph tracker pull resolves it\n",
        "Removed",
    )
