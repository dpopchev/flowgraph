"""The criterion of S-0367: with tracker.state-in-progress Active, an outside item in Active, one in
In Review and one in New, after fgraph config set tracker.state-in-progress-also "Resolved, In
Review" fgraph tracker pull lists the items in Active and In Review as outside with the state each
holds and not the one in New, and the snapshot holds the same two; fgraph config set refuses a
state another key names, naming both keys and writing nothing; with the key unset the pull lists
what it lists today."""

import tomllib
from pathlib import Path

import pytest

from flowgraph.tracker.port import ExternalName, Seen
from tests.functional.fake_git import FakeGit
from tests.tracker.moved import WHEN, pull, pushed
from tests.tracker.pushed import FakeTracker
from tests.tracker.started import run

pytestmark = pytest.mark.functional


def item(number: int, state: str) -> Seen:
    """An outside item of a type the mapping does not hold, in that state, last changed by Ada."""
    return Seen(
        ExternalName(f"AB#{number}"), "Impediment", f"Outside {state}", "", state, "", "Proj",
        "Ada", WHEN,
    )  # fmt: skip


def outside_lines(out: str) -> list[str]:
    """The lines of a pull that are an outside item."""
    return [line for line in out.splitlines() if "\toutside\t" in line]


def setting(repo: FakeGit, key: str, value: str) -> tuple[int, str]:
    """Run fgraph config set on main: its exit status and its error output."""
    done = run(["config", "set", key, value], repo.checkout, repo, FakeTracker())
    return done.status, done.err


@pytest.fixture
def repo(tmp_path: Path) -> FakeGit:
    held = pushed(tmp_path)
    assert setting(held, "tracker.state-in-progress", "Active")[0] == 0
    return held


def area() -> FakeTracker:
    """The area holds an outside item in Active, one in In Review and one in New."""
    return FakeTracker(seen=(item(10, "Active"), item(11, "In Review"), item(12, "New")))


def test_the_pull_lists_the_items_in_active_and_in_review_with_their_states(repo: FakeGit) -> None:
    assert setting(repo, "tracker.state-in-progress-also", "Resolved, In Review")[0] == 0
    assert outside_lines(pull(repo, area()).out) == [
        "AB#10\toutside\tImpediment\tActive\tOutside Active",
        "AB#11\toutside\tImpediment\tIn Review\tOutside In Review",
    ]


def test_the_snapshot_holds_the_same_two_items(repo: FakeGit) -> None:
    setting(repo, "tracker.state-in-progress-also", "Resolved, In Review")
    pull(repo, area())
    held = tomllib.loads((repo.checkout / "local" / "outside.toml").read_text(encoding="utf-8"))
    assert [(each["name"], each["state"]) for each in held["items"]] == [
        ("AB#10", "Active"),
        ("AB#11", "In Review"),
    ]


def test_a_state_another_key_names_is_refused_naming_both_keys(repo: FakeGit) -> None:
    setting(repo, "tracker.state-in-progress-also", "Resolved, In Review")
    refused = setting(repo, "tracker.state-completed", "Resolved")
    assert (refused[0], refused[1].splitlines()[-1]) == (
        2,
        "fgraph: error: tracker.state-completed names Resolved, which"
        " tracker.state-in-progress-also names too: a state is one bucket",
    )


def test_a_state_of_another_key_in_the_list_is_refused_writing_nothing(repo: FakeGit) -> None:
    setting(repo, "tracker.state-completed", "Resolved")
    before = (repo.checkout / ".fgraph" / "config.toml").read_text(encoding="utf-8")
    refused = setting(repo, "tracker.state-in-progress-also", "Resolved, In Review")
    after = (repo.checkout / ".fgraph" / "config.toml").read_text(encoding="utf-8")
    assert (refused[0], after == before) == (2, True)


def test_a_record_with_two_state_keys_on_one_state_still_runs_the_pull(repo: FakeGit) -> None:
    assert setting(repo, "tracker.state-completed", "Done")[0] == 0
    assert (setting(repo, "tracker.state-removed", "Done")[0], pull(repo, area()).status) == (0, 0)


def test_with_the_key_unset_the_pull_lists_the_item_in_the_state_of_its_own_key_alone(
    repo: FakeGit,
) -> None:
    assert [line.split("\t")[0] for line in outside_lines(pull(repo, area()).out)] == ["AB#10"]
