"""The commit of fgraph tracker pull on main names what the pull did: take, put back, remove, and
the kinds of one pull joined by "; " (U-0112#1)."""

from pathlib import Path

import pytest

from flowgraph.tracker.port import ExternalName, Seen
from tests.functional.fake_git import FakeGit
from tests.tracker.moved import now, pull, pushed
from tests.tracker.pushed import FakeTracker

pytestmark = pytest.mark.command

TAKE = "fgraph: take the text of the counterparts edited in the tracker"
PUT_BACK = "fgraph: put back the text of the counterparts edited in the tracker"
WHEN = "2026-12-11T10:00:00Z"


def retitled(title: str, later: str = "To Do") -> tuple[Seen, ...]:
    """The tracker after the push with the title of AB#2 edited by hand, AB#3 as given."""
    edited = Seen(ExternalName("AB#2"), "Issue", title, "", "Doing", "story", "Proj", "Ada", WHEN)
    return (now()[0], edited, now(later=later)[2])


@pytest.fixture
def repo(tmp_path: Path) -> FakeGit:
    return pushed(tmp_path)


def last_subject(repo: FakeGit) -> str:
    """The subject of the last commit of main."""
    return repo.subjects("main")[-1][1]


def test_a_pull_that_takes_text_says_it_took(repo: FakeGit) -> None:
    pull(repo, FakeTracker(seen=retitled("Edited by hand")), "--resolution", "tracker")
    assert last_subject(repo) == TAKE


def test_a_pull_that_puts_text_back_says_it_put_back(repo: FakeGit) -> None:
    pull(repo, FakeTracker(seen=retitled("Edited by hand")), "--resolution", "record")
    assert last_subject(repo) == PUT_BACK


def test_a_pull_that_removes_an_item_names_the_removal(repo: FakeGit) -> None:
    pull(repo, FakeTracker(seen=now(later="Removed")), "--resolution", "tracker")
    assert last_subject(repo) == "fgraph: remove S-0002 removed in the tracker"


def test_a_pull_of_several_kinds_joins_them(repo: FakeGit) -> None:
    tracker = FakeTracker(seen=retitled("Edited by hand", later="Removed"))
    pull(repo, tracker, "--resolution", "tracker")
    assert last_subject(repo) == (
        "fgraph: take the text of the counterparts edited in the tracker; "
        "remove S-0002 removed in the tracker"
    )
