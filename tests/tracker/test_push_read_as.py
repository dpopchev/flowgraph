"""A push or a move leaves a counterpart in a state its bucket lists as it is, with no warning,
and still writes its tags; a move out of the bucket steps it on to the state of the next."""

import dataclasses
from pathlib import Path

import pytest

from flowgraph.cli import read_config
from tests.functional.command import Outcome, fgraph_on_fake
from tests.functional.fake_git import FakeGit
from tests.tracker.pushed import AT, MAPPING, SETUP, FakeTracker, Guarding, token_line

pytestmark = pytest.mark.command

PUSH = ["tracker", "push"]
STORY = "AB#3"
ALSO = '"state-in-progress-also" = "In Review"\n'
BLOCK = ["block", "S-0001", "--reason", "stuck", "--waiting-on", "me"]
LAST = ".fgraph/tracker-last.toml"


def run(argv: list[str], repo: FakeGit, tracker: FakeTracker) -> Outcome:
    """Run the command in the checkout of the fake git, the tracker given."""
    return fgraph_on_fake(
        argv, repo.checkout, repo, AT, load_config=read_config, open_tracker=tracker.open
    )


@pytest.fixture
def repo(tmp_path: Path) -> FakeGit:
    """A record with a Feature, a started Story and a removed Bug, the mapping set with In Review
    listed as in progress, not pushed."""
    made = FakeGit(tmp_path / "project")
    for argv in SETUP:
        run(argv, made, FakeTracker())
    (made.checkout / ".fgraph" / "config.toml").write_text(
        MAPPING + ALSO + token_line(made.checkout), encoding="utf-8"
    )
    made.commit_all(made.checkout, "chore: map the tracker")
    return made


@pytest.fixture
def moved(repo: FakeGit) -> Guarding:
    """The tracker the record is pushed to, the counterpart of S-0001 then moved by a person from
    Doing to In Review."""
    tracker = Guarding()
    run(PUSH, repo, tracker)
    tracker.held[STORY] = ("In Review", frozenset({"story"}))
    return tracker


def test_a_push_leaves_a_counterpart_in_a_listed_state_and_prints_no_warning(
    repo: FakeGit, moved: Guarding
) -> None:
    done = run(PUSH, repo, moved)
    assert (done.status, done.err, moved.held[STORY][0]) == (0, "", "In Review")


def test_a_push_still_writes_the_tags_of_a_counterpart_in_a_listed_state(
    repo: FakeGit, moved: Guarding
) -> None:
    moved.held[STORY] = ("In Review", frozenset())
    run(PUSH, repo, moved)
    assert moved.held[STORY] == ("In Review", frozenset({"story"}))


def test_the_last_written_state_stays_the_one_fgraph_wrote_and_a_second_push_writes_nothing(
    repo: FakeGit, moved: Guarding
) -> None:
    run(PUSH, repo, moved)
    written = (repo.checkout / LAST).read_text(encoding="utf-8")
    steps = len(moved.stepped)
    run(PUSH, repo, moved)
    assert ('state = "Doing"' in written, len(moved.stepped)) == (True, steps)


def test_a_move_that_keeps_the_bucket_leaves_a_counterpart_in_a_listed_state(
    repo: FakeGit, moved: Guarding
) -> None:
    done = run(BLOCK, repo, moved)
    assert (done.status, done.err, moved.held[STORY]) == (
        0,
        "",
        ("In Review", frozenset({"story", "blocked"})),
    )


def test_a_move_out_of_the_bucket_steps_a_counterpart_in_a_state_it_listed(
    repo: FakeGit, moved: Guarding
) -> None:
    done = run(["remove", "S-0001", "--reason", "not wanted"], repo, moved)
    assert (done.status, done.err, moved.held[STORY][0]) == (0, "", "Removed")


def _untracked(*args: object, **kwargs: object):
    """The configuration with no tracker named: a checkout where no move reaches it."""
    config = read_config(*args, **kwargs)  # pyright: ignore[reportArgumentType]
    return dataclasses.replace(config, tracker=dataclasses.replace(config.tracker, name=None))


def test_a_push_steps_a_counterpart_moved_to_a_listed_state_when_the_move_was_not_sent(
    repo: FakeGit, moved: Guarding
) -> None:
    fgraph_on_fake(
        ["remove", "S-0001", "--reason", "not wanted"],
        repo.checkout,
        repo,
        AT,
        load_config=_untracked,
        open_tracker=moved.open,
    )
    done = run(PUSH, repo, moved)
    assert (done.status, done.err, moved.held[STORY][0]) == (0, "", "Removed")


@pytest.mark.parametrize("seen", ["Resolved", "Removed", "To Do"])
def test_a_counterpart_in_a_state_no_key_maps_or_of_another_bucket_is_left_with_a_warning(
    repo: FakeGit, moved: Guarding, seen: str
) -> None:
    moved.held[STORY] = (seen, frozenset({"story"}))
    done = run(PUSH, repo, moved)
    assert (done.err, moved.held[STORY][0]) == (
        f"[WARN] S-0001 AB#3 left as it is: it is {seen} in the tracker, "
        "the record implies Doing -- fgraph tracker pull resolves it\n",
        seen,
    )
