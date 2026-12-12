"""fgraph tracker drift prints one line per change made in the tracker since the last push."""

from pathlib import Path

import pytest

from flowgraph.cli import read_config
from flowgraph.tracker.port import ExternalName, Seen, TrackerError
from tests.functional.command import Outcome, fgraph_on_fake
from tests.functional.fake_git import FakeGit
from tests.tracker.pushed import AT, MAPPING, SETUP, FakeTracker, token_line

pytestmark = pytest.mark.command

PUSH = ["tracker", "push"]
DRIFT = ["tracker", "drift"]
WHEN = "2026-12-11T10:00:00Z"


def run(argv: list[str], repo: FakeGit, tracker: FakeTracker) -> Outcome:
    """Run the command in the checkout of the fake git, the fake tracker given."""
    return fgraph_on_fake(
        argv, repo.checkout, repo, AT, load_config=read_config, open_tracker=tracker.open
    )


def seen(name: str, title: str, state: str, tags: str = "") -> Seen:
    """What the tracker holds of a counterpart, last changed by Ada."""
    return Seen(ExternalName(name), "Issue", title, "", state, tags, "Proj", "Ada", WHEN)


# What the push left in the tracker: the Feature and the Story in progress, the Bug removed.
IN_STEP = (
    seen("AB#1", "A feature", "Doing"),
    seen("AB#2", "A bug", "Removed"),
    seen("AB#3", "A story", "Doing"),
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


def test_a_drift_is_one_line_each_and_a_new_item_is_listed(repo: FakeGit) -> None:
    now = (
        seen("AB#1", "A feature", "To Do"),
        seen("AB#2", "A bug", "Removed"),
        seen("AB#3", "Edited by hand", "Doing"),
        seen("AB#9", "Made by hand", "To Do", "fgraph"),
        seen("AB#10", "Made by a colleague", "To Do"),
        seen("AB#11", "Made for another", "To Do", "other"),
    )
    assert run(DRIFT, repo, FakeTracker(seen=now)).out == (
        "F-0001\tAB#1\tstate\tDoing\tTo Do\tAda\t2026-12-11 10:00\n"
        "S-0001\tAB#3\ttitle\tA story\tEdited by hand\tAda\t2026-12-11 10:00\n"
        "AB#9\tnew\tMade by hand\tfgraph add story --given TODO --when TODO --then TODO "
        "--description '' --external-name 'AB#9' -- 'Made by hand'\n"
    )


@pytest.mark.parametrize("tags", ["fgraph2", "FGraph", "a; fgraph; b"])
def test_an_item_is_new_only_when_a_tag_is_the_whole_value(repo: FakeGit, tags: str) -> None:
    now = (*IN_STEP, seen("AB#9", "Made by hand", "To Do", tags))
    listed = "AB#9\tnew\tMade by hand\t" in run(DRIFT, repo, FakeTracker(seen=now)).out
    assert listed is (tags == "a; fgraph; b")


def test_nothing_changed_says_they_are_in_step_and_exits_0(repo: FakeGit) -> None:
    outcome = run(DRIFT, repo, FakeTracker(seen=IN_STEP))
    assert (outcome.status, outcome.out) == (0, "the record and the tracker are in step\n")


def test_the_drift_writes_nothing_and_makes_no_commit(repo: FakeGit) -> None:
    before = repo.subjects("main")
    run(DRIFT, repo, FakeTracker(seen=(seen("AB#1", "Edited", "Doing"),)))
    assert (repo.subjects("main"), repo.uncommitted(repo.checkout)) == (before, [])


def test_the_drift_reads_the_area_of_the_record(repo: FakeGit) -> None:
    tracker = FakeTracker(seen=IN_STEP)
    run(DRIFT, repo, tracker)
    assert tracker.calls == ["read"]


def test_a_tracker_not_reached_exits_2_naming_why(repo: FakeGit) -> None:
    tracker = FakeTracker(refuses={"read": TrackerError("GET ... returned 503")})
    outcome = run(DRIFT, repo, tracker)
    assert (outcome.status, "returned 503" in outcome.err) == (2, True)


def test_an_unset_area_exits_2_naming_the_key_and_reads_nothing(repo: FakeGit) -> None:
    config = repo.checkout / ".fgraph" / "config.toml"
    config.write_text(config.read_text(encoding="utf-8").replace('area = "Proj"\n', ""))
    tracker = FakeTracker(seen=IN_STEP)
    outcome = run(DRIFT, repo, tracker)
    assert (outcome.status, "tracker.area" in outcome.err, tracker.calls) == (2, True, [])


def test_a_new_item_is_listed_with_the_add_line_pull_prints(repo: FakeGit) -> None:
    made = Seen(
        ExternalName("AB#9"),
        "Issue",
        "Made by hand",
        "<div>what it is</div>",
        "To Do",
        "fgraph; story",
        "Proj",
        "Ada",
        WHEN,
    )
    assert run(DRIFT, repo, FakeTracker(seen=(*IN_STEP, made))).out == (
        "AB#9\tnew\tMade by hand\tfgraph add story --given TODO --when TODO --then TODO "
        "--description 'what it is' --external-name 'AB#9' -- 'Made by hand'\n"
    )


def test_a_new_item_in_the_removed_state_is_not_listed(repo: FakeGit) -> None:
    gone = seen("AB#9", "Made by hand", "Removed", "fgraph")
    outcome = run(DRIFT, repo, FakeTracker(seen=(*IN_STEP, gone)))
    assert outcome.out == "the record and the tracker are in step\n"
