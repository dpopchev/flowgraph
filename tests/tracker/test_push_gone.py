"""A push steps every counterpart the tracker holds, and names each it does not, in one line."""

import tomllib
from pathlib import Path

import pytest

from flowgraph.cli import read_config
from flowgraph.tracker.port import ExternalName, Step, TrackerError
from tests.functional.command import Outcome, fgraph_on_fake
from tests.functional.fake_git import FakeGit
from tests.tracker.pushed import AT, CRITERION, MAPPING, SETUP, FakeTracker, token_line

pytestmark = pytest.mark.command

PUSH = ["tracker", "push"]
LAST = ".fgraph/tracker-last.toml"
LINE = (
    "[WARN] {} gone: the tracker does not hold it, deleted or out of reach of the token "
    "-- nothing is created in its place\n"
)


def run(argv: list[str], repo: FakeGit, tracker: FakeTracker) -> Outcome:
    """Run the command in the checkout of the fake git, the tracker given."""
    return fgraph_on_fake(
        argv, repo.checkout, repo, AT, load_config=read_config, open_tracker=tracker.open
    )


def pushed(tmp_path: Path, setup: tuple[list[str], ...]) -> tuple[FakeGit, FakeTracker]:
    """A record of that setup, mapped and pushed once; the tracker it was pushed to."""
    made = FakeGit(tmp_path / "project")
    for argv in setup:
        run(argv, made, FakeTracker())
    (made.checkout / ".fgraph" / "config.toml").write_text(
        MAPPING + token_line(made.checkout), encoding="utf-8"
    )
    made.commit_all(made.checkout, "chore: map the tracker")
    first = FakeTracker()
    run(PUSH, made, first)
    return made, first


def after(first: FakeTracker, *gone: str) -> FakeTracker:
    """A tracker that holds the counterparts of the first push, each back in To Do, and holds
    none of the names given."""
    held = {name: ("To Do", tags) for name, (_, tags) in first.held.items()}
    return FakeTracker(
        held=held, created=list(first.created), gone=frozenset(ExternalName(each) for each in gone)
    )


def held_last(repo: FakeGit) -> dict[str, dict[str, str]]:
    """What .fgraph/tracker-last.toml keeps."""
    return tomllib.loads((repo.checkout / LAST).read_text(encoding="utf-8"))


@pytest.fixture
def three(tmp_path: Path) -> tuple[FakeGit, FakeTracker]:
    """A Feature (AB#1), a removed Bug (AB#2) and a started Story (AB#3), pushed once."""
    return pushed(tmp_path, SETUP)


def test_a_push_names_the_counterpart_gone_in_one_line_and_exits_0(
    three: tuple[FakeGit, FakeTracker],
) -> None:
    done = run(PUSH, three[0], after(three[1], "AB#1"))
    assert (done.status, done.out, done.err) == (0, "", LINE.format("F-0001 AB#1"))


def test_the_line_does_not_send_to_the_drift_of_the_item(
    three: tuple[FakeGit, FakeTracker],
) -> None:
    assert "drift" not in run(PUSH, three[0], after(three[1], "AB#2")).err


def test_the_counterparts_after_the_gone_one_are_stepped(
    three: tuple[FakeGit, FakeTracker],
) -> None:
    again = after(three[1], "AB#1")
    run(PUSH, three[0], again)
    assert [each.name for each in again.stepped] == ["AB#2", "AB#3"]


def test_the_counterpart_of_a_removed_item_gone_is_named_too(
    three: tuple[FakeGit, FakeTracker],
) -> None:
    assert run(PUSH, three[0], after(three[1], "AB#2")).err == LINE.format("B-0001 AB#2")


def test_two_of_three_gone_are_named_each_and_exit_0(three: tuple[FakeGit, FakeTracker]) -> None:
    done = run(PUSH, three[0], after(three[1], "AB#1", "AB#3"))
    assert (done.status, done.err.count("[WARN]")) == (0, 2)


def test_a_gone_counterpart_is_not_created_again(three: tuple[FakeGit, FakeTracker]) -> None:
    again = after(three[1], "AB#1")
    run(PUSH, three[0], again)
    assert len(again.created) == len(three[1].created)


def test_a_gone_counterpart_keeps_its_name_on_its_item(
    three: tuple[FakeGit, FakeTracker],
) -> None:
    run(PUSH, three[0], after(three[1], "AB#1"))
    held = (three[0].checkout / ".fgraph/items/F-0001.toml").read_text(encoding="utf-8")
    assert 'external_name = "AB#1"' in held


def test_tracker_last_keeps_what_it_held_of_the_gone_one(
    three: tuple[FakeGit, FakeTracker],
) -> None:
    before = held_last(three[0])
    run(PUSH, three[0], after(three[1], "AB#1"))
    assert held_last(three[0])["AB#1"] == before["AB#1"]


def test_tracker_last_keeps_what_was_stepped_after_the_gone_one(
    three: tuple[FakeGit, FakeTracker],
) -> None:
    before = held_last(three[0])
    run(PUSH, three[0], after(three[1], "AB#1"))
    assert held_last(three[0])["AB#3"] == before["AB#3"]


def test_the_next_push_names_it_again_and_creates_nothing(
    three: tuple[FakeGit, FakeTracker],
) -> None:
    repo, first = three
    run(PUSH, repo, after(first, "AB#1"))
    again = after(first, "AB#1")
    done = run(PUSH, repo, again)
    assert (done.status, done.err.count("[WARN]"), len(again.created)) == (0, 1, 3)


def test_an_item_created_in_the_same_push_found_by_its_step_keeps_the_push_a_success(
    three: tuple[FakeGit, FakeTracker],
) -> None:
    repo, first = three
    run(["add", "story", "More", "--parent", "F-0001", "--realizes", "1", *CRITERION], repo, first)
    done = run(PUSH, repo, after(first, "AB#1", "AB#2", "AB#3"))
    assert (done.status, done.err.count("[WARN]")) == (0, 3)


def test_the_tracker_holding_none_of_three_ends_the_push_as_failed(
    three: tuple[FakeGit, FakeTracker],
) -> None:
    done = run(PUSH, three[0], after(three[1], "AB#1", "AB#2", "AB#3"))
    assert (done.status, "[WARN]" in done.err) == (2, False)


def test_the_failure_says_the_tracker_holds_none_and_names_the_keys(
    three: tuple[FakeGit, FakeTracker],
) -> None:
    err = run(PUSH, three[0], after(three[1], "AB#1", "AB#2", "AB#3")).err
    assert (
        "the tracker holds none of the 3 counterparts of the record"
        " -- check tracker.organization and tracker.project of the configuration" in err
    )


def test_what_was_created_before_the_failure_of_none_held_is_committed(
    three: tuple[FakeGit, FakeTracker],
) -> None:
    repo, first = three
    run(["add", "story", "More", "--parent", "F-0001", "--realizes", "1", *CRITERION], repo, first)
    run(PUSH, repo, after(first, "AB#1", "AB#2", "AB#3", "AB#4"))
    held = (repo.checkout / ".fgraph/items/S-0002.toml").read_text(encoding="utf-8")
    assert 'external_name = "AB#4"' in held


def test_two_of_two_gone_end_the_push_as_failed(tmp_path: Path) -> None:
    repo, first = pushed(tmp_path, SETUP[:2])
    assert run(PUSH, repo, after(first, "AB#1", "AB#2")).status == 2


def test_one_of_two_gone_is_named_and_exits_0(tmp_path: Path) -> None:
    repo, first = pushed(tmp_path, SETUP[:2])
    done = run(PUSH, repo, after(first, "AB#2"))
    assert (done.status, done.err) == (0, LINE.format("S-0001 AB#2"))


def test_one_of_one_gone_is_named_and_exits_0(tmp_path: Path) -> None:
    repo, first = pushed(tmp_path, SETUP[:1])
    done = run(PUSH, repo, after(first, "AB#1"))
    assert (done.status, done.err) == (0, LINE.format("F-0001 AB#1"))


class Failing(FakeTracker):
    """A tracker that fails on the Story."""

    def step(self, each: Step) -> None:
        """Raise as a tracker that is down on the Story, else as the fake does."""
        if each.name == "AB#3":
            raise TrackerError("PATCH returned 503")
        super().step(each)


def failing(first: FakeTracker) -> Failing:
    """A tracker that holds none of AB#1 and is down on AB#3."""
    held = {name: ("To Do", tags) for name, (_, tags) in first.held.items()}
    return Failing(held=held, gone=frozenset({ExternalName("AB#1")}))


def test_another_failure_after_a_gone_one_ends_the_push_with_status_2(
    three: tuple[FakeGit, FakeTracker],
) -> None:
    assert run(PUSH, three[0], failing(three[1])).status == 2


def test_another_failure_after_a_gone_one_is_named_beside_its_line(
    three: tuple[FakeGit, FakeTracker],
) -> None:
    err = run(PUSH, three[0], failing(three[1])).err
    assert err.startswith(LINE.format("F-0001 AB#1")) and "PATCH returned 503" in err
