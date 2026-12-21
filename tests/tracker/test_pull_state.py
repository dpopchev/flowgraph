"""fgraph tracker pull lists a counterpart moved to its completed state as a drift the record
cannot take, puts it back under the resolution record and keeps it under tracker and ask; its
item is unchanged."""

import tomllib
from pathlib import Path

import pytest

from flowgraph.tracker.port import ExternalName, Step
from tests.functional.command import Outcome
from tests.functional.fake_git import FakeGit
from tests.tracker.moved import now, pull, pushed, shown
from tests.tracker.pushed import FakeTracker

pytestmark = pytest.mark.command

DONE = now(later="Done")
ASKED = (
    "S-0002  AB#3  state  changed in the tracker by Ada on 2026-12-11 10:00\n"
    "<<<<<<< record\nTo Do\n=======\nDone\n>>>>>>> tracker\n"
    "keep the record:   fgraph tracker pull S-0002 --keep\n"
    "\n1 item asked: S-0002\n"
)
LAST_FILE = ".fgraph/tracker-last.toml"


@pytest.fixture
def repo(tmp_path: Path) -> FakeGit:
    return pushed(tmp_path)


def pulled_under(repo: FakeGit, tracker: FakeTracker, resolution: str) -> Outcome:
    """Pull under the resolution: ask is the key left as it is, the others given for the run."""
    if resolution == "ask":
        return pull(repo, tracker)
    return pull(repo, tracker, "--resolution", resolution)


@pytest.mark.parametrize("resolution", ["tracker", "ask"])
def test_it_is_listed_and_kept(repo: FakeGit, resolution: str) -> None:
    tracker = FakeTracker(seen=DONE)
    outcome = pulled_under(repo, tracker, resolution)
    assert (outcome.status, outcome.out, tracker.stepped) == (0, ASKED, [])


def test_under_ask_nothing_is_committed(repo: FakeGit) -> None:
    before = repo.heads["main"]
    pull(repo, FakeTracker(seen=DONE))
    assert repo.heads["main"] == before


def test_under_record_it_says_the_counterpart_is_put_back(repo: FakeGit) -> None:
    outcome = pull(repo, FakeTracker(seen=DONE), "--resolution", "record")
    assert (outcome.status, outcome.out) == (0, "S-0002\tAB#3\tput back\tstate\n")


def test_under_record_the_counterpart_is_stepped_to_the_state_of_its_item(repo: FakeGit) -> None:
    tracker = FakeTracker(seen=DONE)
    pull(repo, tracker, "--resolution", "record")
    assert tracker.stepped == [Step(ExternalName("AB#3"), "To Do", "story", "blocked", False)]


def test_under_record_the_state_put_back_is_kept(repo: FakeGit) -> None:
    (repo.checkout / LAST_FILE).write_text('["AB#3"]\ntitle = "Later"\n', encoding="utf-8")
    repo.commit_all(repo.checkout, "chore: keep nothing of the state")
    pull(repo, FakeTracker(seen=DONE), "--resolution", "record")
    held = tomllib.loads((repo.checkout / LAST_FILE).read_text(encoding="utf-8"))
    assert (held["AB#3"].get("state"), held["AB#3"].get("blocked")) == ("To Do", "no")


@pytest.mark.parametrize("resolution", ["tracker", "record", "ask"])
def test_its_item_is_unchanged(repo: FakeGit, resolution: str) -> None:
    before = shown(repo, "S-0002")
    pulled_under(repo, FakeTracker(seen=DONE), resolution)
    assert shown(repo, "S-0002") == before
