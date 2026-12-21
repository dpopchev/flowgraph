"""The tool tracker_pull of fgraph mcp refuses an id that begins with a dash."""

from pathlib import Path
from typing import Any

import pytest

from flowgraph.cli import read_config
from flowgraph.tracker.port import ExternalName, Text
from tests.functional.command import Session
from tests.functional.fake_git import FakeGit
from tests.tracker.pushed import CRITERION, MAPPING, SETUP, FakeTracker, token_line
from tests.tracker.test_pull_answer import EDITED, run, seen

pytestmark = pytest.mark.functional

EDITED_TWO = (
    *EDITED[:2],
    seen("AB#3", "A story", "Doing"),
    EDITED[3],
    seen("AB#5", "Next, by hand", "To Do"),
)
FORMS = [
    (["--take"], "--take"),
    (["--resolution", "tracker"], "--resolution"),
    (["--resolution=tracker"], "--resolution=tracker"),
    (["-h"], "-h"),
]
ANSWERS = [None, "keep"]


@pytest.fixture
def repo(tmp_path: Path) -> FakeGit:
    """A record pushed under ask with S-0002 (AB#4) and S-0003 (AB#5) in Backlog."""
    made = FakeGit(tmp_path / "project")
    stories = [["add", "story", each, *CRITERION] for each in ("Later", "Next")]
    for argv in (*SETUP, *stories):
        run(list(argv), made, FakeTracker())
    text = MAPPING + token_line(made.checkout)
    (made.checkout / ".fgraph" / "config.toml").write_text(text, encoding="utf-8")
    made.commit_all(made.checkout, "chore: map the tracker")
    run(["tracker", "push"], made, FakeTracker())
    return made


def called(repo: FakeGit, tracker: FakeTracker, **arguments: Any) -> dict[str, Any]:
    """The result of a call of tracker_pull in a session of the server on the fake tracker."""
    session = Session(
        repo.checkout, open_git=repo.open_git, load_config=read_config, open_tracker=tracker.open
    )
    given = {"directory": str(repo.checkout), **arguments}
    return session.request("tools/call", {"name": "tracker_pull", "arguments": given})["result"]


def arguments_of(ids: list[str], answer: str | None) -> dict[str, Any]:
    return {"ids": ids} if answer is None else {"ids": ids, "answer": answer}


@pytest.mark.parametrize("answer", ANSWERS)
@pytest.mark.parametrize(("ids", "first"), FORMS)
def test_an_id_with_a_dash_is_an_error_that_holds_the_line(
    repo: FakeGit, ids: list[str], first: str, answer: str | None
) -> None:
    result = called(repo, FakeTracker(seen=EDITED_TWO), **arguments_of(ids, answer))
    assert (result["isError"], result["content"][0]["text"]) == (
        True,
        f"refused: {first} is no id of an item: an id does not begin with a dash",
    )


@pytest.mark.parametrize("answer", ANSWERS)
@pytest.mark.parametrize(("ids", "first"), FORMS)
def test_an_id_with_a_dash_makes_no_call_to_the_tracker(
    repo: FakeGit, ids: list[str], first: str, answer: str | None
) -> None:
    tracker = FakeTracker(seen=EDITED_TWO)
    called(repo, tracker, **arguments_of(ids, answer))
    assert (first, tracker.calls, tracker.texts) == (first, [], [])


@pytest.mark.parametrize("answer", ANSWERS)
@pytest.mark.parametrize(("ids", "first"), FORMS)
def test_an_id_with_a_dash_makes_no_commit(
    repo: FakeGit, ids: list[str], first: str, answer: str | None
) -> None:
    before = repo.subjects("main")
    called(repo, FakeTracker(seen=EDITED_TWO), **arguments_of(ids, answer))
    assert (first, repo.subjects("main")) == (first, before)


def test_an_id_of_an_item_with_keep_is_still_answered(repo: FakeGit) -> None:
    tracker = FakeTracker(seen=EDITED_TWO)
    called(repo, tracker, ids=["S-0002"], answer="keep")
    assert tracker.texts == [Text(ExternalName("AB#4"), "Later", "")]
