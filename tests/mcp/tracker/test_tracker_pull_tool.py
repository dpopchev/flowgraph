"""The tool tracker_pull of fgraph mcp lists the drifts asked and answers those of the ids given."""

from pathlib import Path
from typing import Any

import pytest

from flowgraph.cli import read_config
from flowgraph.mcp.reads import READ_TOOLS
from flowgraph.mcp.stdio import SERVED
from flowgraph.tracker.port import ExternalName, Text
from tests.functional.command import Session
from tests.functional.fake_git import FakeGit
from tests.tracker.pushed import CRITERION, MAPPING, SETUP, FakeTracker, token_line
from tests.tracker.test_pull_answer import EDITED, PULL, run, seen

pytestmark = pytest.mark.functional

# The tracker once Ada edited the titles of S-0002 (AB#4) and S-0003 (AB#5).
EDITED_TWO = (
    *EDITED[:2],
    seen("AB#3", "A story", "Doing"),
    EDITED[3],
    seen("AB#5", "Next, by hand", "To Do"),
)
NO_ID = "refused: an answer needs the id of an item; an answer for every item is the developer's"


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


def text_of(result: dict[str, Any]) -> str:
    return str(result["content"][0]["text"])


def test_with_no_argument_the_text_is_what_the_command_prints(repo: FakeGit) -> None:
    result = called(repo, FakeTracker(seen=EDITED_TWO))
    expected = run(PULL, repo, FakeTracker(seen=EDITED_TWO)).out
    assert (text_of(result), "2 items asked: S-0002, S-0003" in expected) == (expected, True)


def test_with_no_argument_nothing_is_written_in_the_tracker(repo: FakeGit) -> None:
    tracker = FakeTracker(seen=EDITED_TWO)
    before = repo.subjects("main")
    called(repo, tracker)
    assert (tracker.texts, repo.subjects("main")) == ([], before)


def test_keep_puts_the_counterpart_back_and_lists_the_other(repo: FakeGit) -> None:
    tracker = FakeTracker(seen=EDITED_TWO)
    result = called(repo, tracker, ids=["S-0002"], answer="keep")
    assert (text_of(result).startswith("S-0002\tAB#4\tput back\ttitle\n"), tracker.texts) == (
        True,
        [Text(ExternalName("AB#4"), "Later", "")],
    )


def test_take_takes_the_title_of_the_counterpart(repo: FakeGit) -> None:
    result = called(repo, FakeTracker(seen=EDITED_TWO), ids=["S-0002"], answer="take")
    shown = run(["show", "S-0002", "--format", "json"], repo, FakeTracker()).out
    assert ("S-0002\tAB#4\ttaken\ttitle\n" in text_of(result), "Later, by hand" in shown) == (
        True,
        True,
    )


def test_an_answer_with_no_id_is_refused_and_writes_nothing(repo: FakeGit) -> None:
    tracker = FakeTracker(seen=EDITED_TWO)
    before = repo.subjects("main")
    result = called(repo, tracker, answer="take")
    assert (result["isError"], text_of(result), tracker.calls, repo.subjects("main")) == (
        True,
        NO_ID,
        [],
        before,
    )


def test_an_answer_that_is_neither_keep_nor_take_is_refused(repo: FakeGit) -> None:
    tracker = FakeTracker(seen=EDITED_TWO)
    result = called(repo, tracker, ids=["S-0002"], answer="both")
    assert (result["isError"], text_of(result), tracker.calls) == (
        True,
        "the arguments of tracker_pull are refused: answer: Input should be 'keep' or 'take'",
        [],
    )


def test_the_tool_is_served_as_a_write() -> None:
    names = [each.name for each in SERVED]
    assert ("tracker_pull" in names, "tracker_pull" in [each.name for each in READ_TOOLS]) == (
        True,
        False,
    )
