"""The criterion of S-0170: the tool status of fgraph mcp answers a big record in the result itself.

Run end to end on a record whose fgraph status --format json prints more than 50,000 characters,
the bound the suite asserts for a text result: the tool gives the short document -- each bucket
with its whole count and its first items, no work item holding its Tasks -- while the command
line still prints the whole document.
"""

import json
import os
import subprocess
import sys
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import pytest

from flowgraph.cli import open_files, run

pytestmark = pytest.mark.functional

XFAIL = pytest.mark.xfail(strict=True, reason="S-0170: the tool status gives the whole document")
BOUND = 50_000
STORIES = 40
CRITERION = ("--given", "a state", "--when", "an action", "--then", "another")
NOW = datetime(2026, 1, 1, tzinfo=UTC)


@dataclass(frozen=True)
class Outcome:
    """What one run of the command left: its exit status, its output and its error output."""

    status: int
    out: str
    err: str


def fgraph(argv: list[str], cwd: Path) -> Outcome:
    """Run the command in cwd, whose record is `.fgraph/`; exit 2 when argparse refuses it."""
    (cwd / ".fgraph").mkdir(exist_ok=True)
    out: list[str] = []
    err: list[str] = []
    try:
        status = run(
            argv,
            cwd,
            Path.is_dir,
            out.append,
            err.append,
            open_store=open_files,
            open_git=lambda _: None,
            now=lambda: NOW,
        )
    except SystemExit as refused:  # argparse refuses an option it does not know, before the run
        status = int(str(refused.code))
    return Outcome(status, "".join(out), "".join(err))


def story(title: str, *more: str) -> list[str]:
    """The command that adds a Story of that title."""
    return ["add", "story", title, *CRITERION, *more]


def task(parent: str) -> list[str]:
    """The command that adds a Task to that work item."""
    return ["add", "task", "a task title", "--parent", parent, "--output", "an output"]


def script() -> list[list[str]]:
    """The commands that fill the record: a Feature, forty big Stories, one started."""
    commands = [["add", "feature", "a feature title", "--criterion", "a developer sees it"]]
    for number in range(1, STORIES + 4):
        title = f"story {number:02d} " + "x" * 1500
        under = ("--parent", "F-0001") if number <= 2 else ()
        commands += [story(title if number > 2 else f"story {number:02d}", *under)]
        commands += [task(f"S-{number:04d}")]
    # a Feature the queue does not place is listed last: put it first, so a top of 1 names it
    commands += [["reorder", "F-0001", "--before", "S-0003"]]
    commands += [["start", f"S-{STORIES + 3:04d}"]]
    return commands


def environment(base: Path) -> dict[str, str]:
    """The environment of every run: no git configuration of the developer is read."""
    empty = base / "gitconfig"
    empty.write_text("")
    return {**os.environ, "GIT_CONFIG_GLOBAL": str(empty), "GIT_CONFIG_NOSYSTEM": "1"}


def messages(record: Path) -> str:
    """The messages of a session that initializes and calls the tool status once."""
    sent: list[dict[str, Any]] = [
        {
            "jsonrpc": "2.0",
            "id": 0,
            "method": "initialize",
            "params": {
                "protocolVersion": "2025-11-25",
                "capabilities": {},
                "clientInfo": {"name": "a-client", "version": "1"},
            },
        },
        {"jsonrpc": "2.0", "method": "notifications/initialized"},
        {
            "jsonrpc": "2.0",
            "id": 1,
            "method": "tools/call",
            "params": {"name": "status", "arguments": {"directory": str(record)}},
        },
    ]
    return "".join(json.dumps(message) + "\n" for message in sent)


@pytest.fixture(scope="module")
def record(tmp_path_factory: pytest.TempPathFactory) -> Path:
    path = tmp_path_factory.mktemp("project")
    for argv in script():
        assert fgraph(argv, path).status == 0
    return path


@pytest.fixture(scope="module")
def whole(record: Path) -> Outcome:
    return fgraph(["status", "--format", "json"], record)


@pytest.fixture(scope="module")
def short(record: Path) -> Outcome:
    return fgraph(["status", "--format", "json", "--short"], record)


@pytest.fixture(scope="module")
def session(
    record: Path, tmp_path_factory: pytest.TempPathFactory
) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, "-m", "flowgraph.cli", "mcp"],
        cwd=record,
        env=environment(tmp_path_factory.mktemp("environment")),
        input=messages(record),
        capture_output=True,
        text=True,
        timeout=60,
    )


@pytest.fixture(scope="module")
def called(session: subprocess.CompletedProcess[str]) -> dict[str, Any]:
    """The result of the reply under id 1, or an empty one."""
    for line in session.stdout.splitlines():
        message = json.loads(line)
        if message.get("id") == 1:
            return message.get("result", {})
    return {}


@pytest.fixture(scope="module")
def given(called: dict[str, Any]) -> dict[str, Any]:
    """The document the tool gave."""
    return json.loads(called["content"][0]["text"])


def bucket(document: dict[str, Any], name: str) -> dict[str, Any]:
    """The bucket of that name of the document."""
    return next(each for each in document["buckets"] if each["name"] == name)


def counts(document: dict[str, Any]) -> list[tuple[str, int]]:
    """The name and the count of each bucket."""
    return [(each["name"], each["count"]) for each in document["buckets"]]


def work_items(document: dict[str, Any]) -> list[dict[str, Any]]:
    """Every work item of the document, in a bucket or under a Feature."""
    found: list[dict[str, Any]] = []
    for each in document["buckets"]:
        for entry in each["items"]:
            found += entry.get("work_items", [entry])
    return found


def test_the_record_prints_more_than_the_bound_whole(whole: Outcome) -> None:
    assert len(whole.out) > BOUND


def test_the_command_line_still_holds_the_tasks_of_a_work_item(whole: Outcome) -> None:
    assert all("tasks" in each for each in work_items(json.loads(whole.out)))


def test_the_call_is_no_tool_error(called: dict[str, Any]) -> None:
    assert called.get("isError", False) is False


def test_the_session_exits_with_zero(session: subprocess.CompletedProcess[str]) -> None:
    assert session.returncode == 0


def test_the_buckets_hold_the_counts_of_the_whole_document(
    given: dict[str, Any], whole: Outcome
) -> None:
    assert counts(given) == counts(json.loads(whole.out))


@pytest.mark.parametrize("key", ["can_start", "next_to_start", "ready_for_review"])
def test_the_call_holds_what_the_whole_document_holds(
    key: str, given: dict[str, Any], whole: Outcome
) -> None:
    assert given[key] == json.loads(whole.out)[key]


def test_the_feature_of_the_backlog_lists_its_two_work_items(given: dict[str, Any]) -> None:
    feature = bucket(given, "backlog")["items"][0]
    assert [each["id"] for each in feature["work_items"]] == ["S-0001", "S-0002"]


@XFAIL
def test_the_text_of_the_result_is_under_the_bound(called: dict[str, Any]) -> None:
    assert len(called["content"][0]["text"]) < BOUND


@XFAIL
def test_the_content_is_one_text_that_the_short_document_prints(
    called: dict[str, Any], short: Outcome
) -> None:
    assert called["content"] == [{"type": "text", "text": short.out}]


@XFAIL
def test_the_backlog_lists_one_item(given: dict[str, Any]) -> None:
    assert len(bucket(given, "backlog")["items"]) == 1


@XFAIL
def test_no_item_holds_its_tasks(given: dict[str, Any]) -> None:
    assert not any("tasks" in each for each in work_items(given))
