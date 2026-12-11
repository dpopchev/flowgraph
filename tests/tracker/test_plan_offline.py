"""The plan of the counterparts makes no network call and reads no token of the environment."""

import socket
from datetime import UTC, datetime
from pathlib import Path

import pytest

from flowgraph.cli import read_config
from tests.functional.command import Outcome, fgraph

pytestmark = pytest.mark.command

AT = datetime(2026, 1, 1, 12, tzinfo=UTC)
TOKENS = ("AZURE_DEVOPS_TOKEN", "AZURE_DEVOPS_EXT_PAT", "SYSTEM_ACCESSTOKEN")
ADD_STORY = [
    *("add", "story", "a title"),
    *("--given", "a state", "--when", "an action", "--then", "another"),
]
SETTINGS = (
    ("tracker.name", "azure-devops"),
    ("tracker.type-story", "Issue"),
    *((f"tracker.state-{bucket}", f"State {bucket}") for bucket in ("backlog", "in-progress")),
    ("tracker.state-completed", "Done"),
    ("tracker.state-removed", "Removed"),
    ("tracker.tag-story", "story"),
    ("tracker.area", "Proj"),
    ("tracker.iteration", "Sprint 1"),
)


def run(argv: list[str], cwd: Path) -> Outcome:
    """Run the command in cwd at a fixed time, the configuration of the record read."""
    return fgraph(argv, cwd, AT, load_config=read_config, wait=lambda _: None, width=lambda: None)


def planned(cwd: Path) -> Outcome:
    """The plan of a record with a Story, the tracker keys set."""
    cwd.mkdir()
    run(ADD_STORY, cwd)
    for key, value in SETTINGS:
        run(["config", "set", key, value], cwd)
    return run(["tracker", "plan"], cwd)


def refuse_the_network(*_: object, **__: object) -> None:
    """Stand in for a socket: any attempt to open one fails the run."""
    raise AssertionError("the plan opened a socket")


def test_the_plan_is_the_same_with_the_network_refused_and_no_token_set(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    baseline = planned(tmp_path / "baseline")
    for token in TOKENS:
        monkeypatch.delenv(token, raising=False)
    monkeypatch.setattr(socket, "socket", refuse_the_network)
    offline = planned(tmp_path / "offline")
    assert offline.out == baseline.out
