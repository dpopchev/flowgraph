"""The tool tracker_pull of fgraph mcp answers an answer for an id with no drift to answer as an
error of the tool, with nothing written (B-0252).

Run on the fake of git and the fake tracker of tests/tracker/pushed.py; no socket is opened.
"""

from pathlib import Path
from typing import Any

import pytest

from flowgraph.cli import read_config
from tests.functional.command import Session
from tests.functional.fake_git import FakeGit
from tests.tracker.pushed import CRITERION, MAPPING, SETUP, FakeTracker, token_line
from tests.tracker.test_pull_answer import EDITED, run

pytestmark = pytest.mark.functional

ASKED = "fgraph: error: {ids} has no drift to answer: fgraph tracker pull lists the items asked"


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


def test_keep_of_an_id_of_no_item_is_an_error_of_the_tool(repo: FakeGit) -> None:
    result = called(repo, FakeTracker(seen=EDITED), ids=["S-0099"], answer="keep")
    assert (result.get("isError", False), result["content"][0]["text"]) == (
        True,
        ASKED.format(ids="S-0099"),
    )


def test_take_of_an_id_with_no_drift_is_an_error_of_the_tool(repo: FakeGit) -> None:
    result = called(repo, FakeTracker(seen=EDITED), ids=["F-0001"], answer="take")
    assert (result.get("isError", False), result["content"][0]["text"]) == (
        True,
        ASKED.format(ids="F-0001"),
    )


def test_a_refused_answer_of_the_tool_writes_nothing(repo: FakeGit) -> None:
    tracker = FakeTracker(seen=EDITED)
    before = repo.heads["main"]
    called(repo, tracker, ids=["S-0099"], answer="keep")
    assert (repo.heads["main"], tracker.texts) == (before, [])
