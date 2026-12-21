"""The tools tracker_plan and tracker_drift of fgraph mcp answer what their commands print."""

from pathlib import Path
from typing import Any

import pytest

from flowgraph.cli import read_config
from flowgraph.mcp.stdio import SERVED
from flowgraph.tracker.port import ExternalName, Seen
from tests.functional.command import Session, fgraph_on_fake
from tests.functional.fake_git import FakeGit
from tests.tracker.pushed import AT, MAPPING, SETUP, FakeTracker, token_line

pytestmark = pytest.mark.functional

WHEN = "2026-12-11T10:00:00Z"
NO_TRACKER = "fgraph: error: no tracker is set: set tracker.name with fgraph config set"


def seen(name: str, title: str, state: str) -> Seen:
    """What the tracker holds of a counterpart, last changed by Ada."""
    return Seen(ExternalName(name), "Issue", title, "", state, "", "Proj", "Ada", WHEN)


# The tracker as the push left it, the title of the counterpart of S-0001 edited by hand.
EDITED = (
    seen("AB#1", "A feature", "Doing"),
    seen("AB#2", "A bug", "Removed"),
    seen("AB#3", "Edited by hand", "Doing"),
)


def made(tmp_path: Path, mapped: bool) -> FakeGit:
    """A record of the setup, pushed to a fake tracker when mapped."""
    repo = FakeGit(tmp_path / "project")
    for argv in SETUP:
        fgraph_on_fake(argv, repo.checkout, repo, AT, load_config=read_config)
    if mapped:
        (repo.checkout / ".fgraph" / "config.toml").write_text(
            MAPPING + token_line(repo.checkout), encoding="utf-8"
        )
        repo.commit_all(repo.checkout, "chore: map the tracker")
        fgraph_on_fake(
            ["tracker", "push"],
            repo.checkout,
            repo,
            AT,
            load_config=read_config,
            open_tracker=FakeTracker().open,
        )
    return repo


def printed(repo: FakeGit, command: str, tracker: FakeTracker) -> str:
    """What the command of the tracker prints on the fake tracker."""
    return fgraph_on_fake(
        ["tracker", command],
        repo.checkout,
        repo,
        AT,
        load_config=read_config,
        open_tracker=tracker.open,
    ).out


def called(repo: FakeGit, tool: str, tracker: FakeTracker) -> dict[str, Any]:
    """The result of a call of the tool in a session of the server on the fake tracker."""
    session = Session(
        repo.checkout,
        open_git=repo.open_git,
        load_config=read_config,
        open_tracker=tracker.open,
    )
    return session.call(tool, directory=str(repo.checkout))["result"]


@pytest.fixture
def pushed(tmp_path: Path) -> FakeGit:
    """A record pushed to a tracker."""
    return made(tmp_path, mapped=True)


def test_the_text_of_tracker_plan_is_what_the_command_prints(pushed: FakeGit) -> None:
    result = called(pushed, "tracker_plan", FakeTracker())
    assert result["content"][0]["text"] == printed(pushed, "plan", FakeTracker())


def test_tracker_plan_makes_no_call_to_the_tracker(pushed: FakeGit) -> None:
    tracker = FakeTracker()
    called(pushed, "tracker_plan", tracker)
    assert tracker.calls == []


def test_the_text_of_tracker_drift_is_what_the_command_prints(pushed: FakeGit) -> None:
    result = called(pushed, "tracker_drift", FakeTracker(seen=EDITED))
    expected = printed(pushed, "drift", FakeTracker(seen=EDITED))
    assert (result["content"][0]["text"], "S-0001\tAB#3\ttitle" in expected) == (expected, True)


def test_tracker_drift_writes_nothing_in_the_record_or_the_tracker(pushed: FakeGit) -> None:
    tracker = FakeTracker(seen=EDITED)
    before = pushed.subjects("main")
    called(pushed, "tracker_drift", tracker)
    after = (pushed.subjects("main"), pushed.uncommitted(pushed.checkout), tracker.calls)
    assert after == (before, [], ["read"])


@pytest.mark.parametrize("tool", ["tracker_plan", "tracker_drift"])
def test_with_no_tracker_set_a_tool_is_an_error_holding_the_line(tmp_path: Path, tool: str) -> None:
    result = called(made(tmp_path, mapped=False), tool, FakeTracker())
    assert (result["isError"], NO_TRACKER in result["content"][0]["text"]) == (True, True)


@pytest.mark.parametrize("tool", ["tracker_plan", "tracker_drift"])
def test_each_description_says_it_writes_nothing(tool: str) -> None:
    descriptions = {item.name: item.description for item in SERVED}
    assert "writes nothing" in descriptions[tool]
