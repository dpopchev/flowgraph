"""A push brings the counterparts of the items it names in step: the state of a move is sent."""

from pathlib import Path

import pytest

from flowgraph.cli import read_config
from flowgraph.tracker.port import ExternalName, Step, TrackerError
from tests.functional.command import Outcome, fgraph_on_fake
from tests.functional.fake_git import FakeGit
from tests.tracker.pushed import AT, MAPPING, SETUP, FakeTracker, token_line

pytestmark = pytest.mark.command

PUSH = ["tracker", "push"]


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


def test_a_push_after_a_start_sends_the_state_of_its_bucket(repo: FakeGit) -> None:
    first = FakeTracker()
    run(PUSH, repo, first)
    run(["block", "S-0001", "--reason", "stuck", "--waiting-on", "me"], repo, first)
    run(PUSH, repo, first)
    assert first.stepped[-1] == Step(
        ExternalName("AB#3"), "Doing", "story", "blocked", True, ("Doing",)
    )


class FailingStep(FakeTracker):
    """A tracker whose step fails."""

    def step(self, each: Step) -> None:
        """Fail as a tracker that is down."""
        raise TrackerError("PATCH returned 503")


def test_a_failing_step_ends_the_push_with_exit_2_and_keeps_the_names(repo: FakeGit) -> None:
    failing = FailingStep()
    done = run(PUSH, repo, failing)
    assert (done.status, len(failing.created)) == (2, 3)
