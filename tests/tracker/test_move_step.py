"""A move of a work item brings its counterpart in step, after the record is committed."""

from pathlib import Path

import pytest

from flowgraph.cli import read_config
from flowgraph.tracker.port import ExternalName, Step, TrackerError
from tests.functional.command import Outcome, fgraph_on_fake
from tests.functional.fake_git import FakeGit
from tests.tracker.pushed import AT, CRITERION, MAPPING, SETUP, FakeTracker, token_line

pytestmark = pytest.mark.command

PUSH = ["tracker", "push"]
SECOND = (
    ["add", "story", "Second", "--parent", "F-0001", "--realizes", "1", *CRITERION],
    ["add", "task", "Another task", "--parent", "S-0002", "--output", "a file"],
)


class FailingStep(FakeTracker):
    """A tracker whose step fails, as one that is down."""

    def step(self, each: Step) -> None:
        """Fail with the status of a tracker that is down."""
        raise TrackerError("PATCH returned 503")


def run(argv: list[str], repo: FakeGit, tracker: FakeTracker) -> Outcome:
    """Run the command in the checkout of the fake git, the tracker given."""
    return fgraph_on_fake(
        argv, repo.checkout, repo, AT, load_config=read_config, open_tracker=tracker.open
    )


@pytest.fixture
def repo(tmp_path: Path) -> FakeGit:
    """A record with a second Story in Backlog, the mapping set."""
    made = FakeGit(tmp_path / "project")
    for argv in (*SETUP, *SECOND):
        run(argv, made, FakeTracker())
    (made.checkout / ".fgraph" / "config.toml").write_text(
        MAPPING + token_line(made.checkout), encoding="utf-8"
    )
    made.commit_all(made.checkout, "chore: map the tracker")
    return made


@pytest.fixture
def pushed(repo: FakeGit) -> FakeTracker:
    """The tracker the record is pushed to, holding every counterpart in step."""
    tracker = FakeTracker()
    run(PUSH, repo, tracker)
    return tracker


def test_the_start_of_a_pushed_item_steps_its_counterpart_to_the_mapped_state(
    repo: FakeGit, pushed: FakeTracker
) -> None:
    run(["start", "S-0002"], repo, pushed)
    assert pushed.stepped[-1] == Step(
        ExternalName("AB#4"), "Doing", "story", "blocked", False, ("To Do",)
    )


def test_a_move_the_tracker_does_not_reach_exits_0_with_one_warning(
    repo: FakeGit, pushed: FakeTracker
) -> None:
    done = run(["start", "S-0002"], repo, FailingStep())
    assert (done.status, done.err) == (
        0,
        "[WARN] tracker not reached: S-0002 -- fgraph tracker push brings them in step: "
        "PATCH returned 503\n",
    )


def test_a_move_the_tracker_does_not_reach_stands_in_the_record(
    repo: FakeGit, pushed: FakeTracker
) -> None:
    before = len(repo.subjects("main"))
    run(["start", "S-0002"], repo, FailingStep())
    assert len(repo.subjects("main")) == before + 1


def test_the_next_push_brings_the_item_the_move_left_behind_in_step(
    repo: FakeGit, pushed: FakeTracker
) -> None:
    run(["start", "S-0002"], repo, FailingStep())
    run(PUSH, repo, pushed)
    assert pushed.stepped[-1].name == "AB#4"


def test_a_record_with_no_tracker_table_opens_no_tracker(tmp_path: Path) -> None:
    made = FakeGit(tmp_path / "project")
    fake = FakeTracker()
    for argv in (*SETUP, *SECOND, ["start", "S-0002"]):
        run(argv, made, fake)
    assert fake.opened == []
