"""fgraph tracker pull ID --resolution tracker|record answers the drift of the items given alone.

--resolution overrides tracker.resolution-text for the run; given ids, only their drifts are
answered and the drift of every other item is listed as asked. Run on the fake of git and the
fake tracker of tests/tracker/pushed.py; no socket is opened.
"""

import json
from pathlib import Path

import pytest

from flowgraph.cli import read_config
from flowgraph.tracker.port import ExternalName, Seen, Text
from tests.functional.command import Outcome, fgraph_on_fake
from tests.functional.fake_git import FakeGit
from tests.tracker.pushed import AT, CRITERION, MAPPING, SETUP, FakeTracker, token_line

pytestmark = pytest.mark.command

PULL = ["tracker", "pull"]
WHEN = "2026-12-11T10:00:00Z"


def seen(name: str, title: str, state: str) -> Seen:
    """What the tracker holds of a counterpart, last changed by Ada."""
    return Seen(ExternalName(name), "Issue", title, "", state, "", "Proj", "Ada", WHEN)


# The tracker once Ada edited the titles of S-0001 (AB#3) and S-0002 (AB#4).
EDITED = (
    seen("AB#1", "A feature", "Doing"),
    seen("AB#2", "A bug", "Removed"),
    seen("AB#3", "Edited by hand", "Doing"),
    seen("AB#4", "Later, by hand", "To Do"),
)
ASKED_S1 = (
    "S-0001  AB#3  title  changed in the tracker by Ada on 2026-12-11 10:00\n"
    "<<<<<<< record\nA story\n=======\nEdited by hand\n>>>>>>> tracker\n"
    "keep the record:   fgraph tracker pull S-0001 --keep\n"
    "take the tracker:  fgraph tracker pull S-0001 --take\n"
    "\n1 item asked: S-0001\n"
)
ASKED_S2 = (
    "S-0002  AB#4  title  changed in the tracker by Ada on 2026-12-11 10:00\n"
    "<<<<<<< record\nLater\n=======\nLater, by hand\n>>>>>>> tracker\n"
    "keep the record:   fgraph tracker pull S-0002 --keep\n"
    "take the tracker:  fgraph tracker pull S-0002 --take\n"
    "\n1 item asked: S-0002\n"
)


def run(argv: list[str], repo: FakeGit, tracker: FakeTracker) -> Outcome:
    """Run the command in the checkout of the fake git, the fake tracker given."""
    return fgraph_on_fake(
        argv, repo.checkout, repo, AT, load_config=read_config, open_tracker=tracker.open
    )


def pushed(tmp_path: Path, resolution: str | None) -> FakeGit:
    """A record with a Feature, a started Story, a removed Bug and a Story in Backlog, pushed,
    the resolution of text set unless none."""
    repo = FakeGit(tmp_path / "project")
    for argv in (*SETUP, ["add", "story", "Later", *CRITERION]):
        run(list(argv), repo, FakeTracker())
    said = "" if resolution is None else f'"resolution-text" = "{resolution}"\n'
    text = MAPPING + token_line(repo.checkout) + said
    (repo.checkout / ".fgraph" / "config.toml").write_text(text, encoding="utf-8")
    repo.commit_all(repo.checkout, "chore: map the tracker")
    run(["tracker", "push"], repo, FakeTracker())
    return repo


def title(repo: FakeGit, item: str) -> str:
    """The title of the item, as fgraph show prints it in JSON."""
    shown = run(["show", item, "--format", "json"], repo, FakeTracker()).out
    return str(json.loads(shown)["title"])


class TestAnIdTakenUnderAsk:
    @pytest.fixture
    def repo(self, tmp_path: Path) -> FakeGit:
        return pushed(tmp_path, None)

    @pytest.fixture
    def pulled(self, repo: FakeGit) -> Outcome:
        return run([*PULL, "S-0001", "--resolution", "tracker"], repo, FakeTracker(seen=EDITED))

    def test_it_takes_the_item_given_and_lists_the_other(self, pulled: Outcome) -> None:
        assert (pulled.status, pulled.out) == (0, "S-0001\tAB#3\ttaken\ttitle\n" + ASKED_S2)

    def test_the_item_given_takes_the_title(self, pulled: Outcome, repo: FakeGit) -> None:
        assert title(repo, "S-0001") == "Edited by hand"

    def test_the_other_item_keeps_its_title(self, pulled: Outcome, repo: FakeGit) -> None:
        assert title(repo, "S-0002") == "Later"


def test_a_resolution_with_no_id_overrides_the_key_for_every_item(tmp_path: Path) -> None:
    repo = pushed(tmp_path, None)
    tracker = FakeTracker(seen=EDITED)
    run([*PULL, "--resolution", "record"], repo, tracker)
    assert tracker.texts == [
        Text(ExternalName("AB#3"), "A story", ""),
        Text(ExternalName("AB#4"), "Later", ""),
    ]


def test_an_id_put_back_under_tracker_lists_the_other_as_asked(tmp_path: Path) -> None:
    repo = pushed(tmp_path, "tracker")
    tracker = FakeTracker(seen=EDITED)
    pulled = run([*PULL, "S-0002", "--resolution", "record"], repo, tracker)
    assert (pulled.out, tracker.texts) == (
        "S-0002\tAB#4\tput back\ttitle\n" + ASKED_S1,
        [Text(ExternalName("AB#4"), "Later", "")],
    )


def test_an_id_with_no_resolution_is_answered_by_the_key(tmp_path: Path) -> None:
    repo = pushed(tmp_path, "tracker")
    pulled = run([*PULL, "S-0001"], repo, FakeTracker(seen=EDITED))
    assert pulled.out == "S-0001\tAB#3\ttaken\ttitle\n" + ASKED_S2


@pytest.mark.parametrize("word", ["ask", "maybe"])
def test_a_resolution_other_than_record_or_tracker_exits_2(tmp_path: Path, word: str) -> None:
    repo = pushed(tmp_path, None)
    before = repo.heads["main"]
    pulled = run([*PULL, "--resolution", word], repo, FakeTracker(seen=EDITED))
    assert (pulled.status, repo.heads["main"]) == (2, before)
