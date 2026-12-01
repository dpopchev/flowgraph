"""The criterion of B-0048: the tool note of fgraph mcp takes the options of fgraph note.

Run end to end as a real process, `fgraph mcp`, given on its stdin the messages of an agent session
that notes a standing decision about a term, governing a file and superseding a line, and an open
finding, on a record holding a story about a term.
"""

import json
import os
import subprocess
import sys
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import pytest

pytestmark = pytest.mark.functional

XFAIL = pytest.mark.xfail(strict=True, reason="B-0048: the tool note takes kind and text alone")

SCRIPT: Sequence[Sequence[str]] = (
    ("add", "term", "gate", "--means", "a check before a landing"),
    (
        "add",
        "story",
        "the story title",
        "--given",
        "a state",
        "--when",
        "an action",
        "--then",
        "another",
    ),
    ("note", "S-0001", "--decision", "keep one store"),
)
REFUSED = "the arguments of note are refused: mark: Input should be 'standing' or 'open'"


@dataclass(frozen=True)
class Outcome:
    """What one run of the command left: its exit status, its output and its error output."""

    status: int
    out: str
    err: str


def environment(base: Path) -> dict[str, str]:
    """The environment of every run: no git configuration of the developer is read."""
    empty = base / "gitconfig"
    empty.write_text("")
    return {**os.environ, "GIT_CONFIG_GLOBAL": str(empty), "GIT_CONFIG_NOSYSTEM": "1"}


def cli(record: Path, environ: dict[str, str], *argv: str) -> Outcome:
    """Run fgraph as a process in the record, with that environment."""
    done = subprocess.run(
        [sys.executable, "-m", "flowgraph.cli", *argv],
        cwd=record,
        env=environ,
        capture_output=True,
        text=True,
        timeout=60,
    )
    return Outcome(done.returncode, done.stdout, done.stderr)


@dataclass(frozen=True)
class Record:
    """A directory holding a record, and the environment fgraph is run with there."""

    path: Path
    environ: dict[str, str]

    def cli(self, *argv: str) -> Outcome:
        return cli(self.path, self.environ, *argv)


@pytest.fixture(scope="module")
def record(tmp_path_factory: pytest.TempPathFactory) -> Record:
    path = tmp_path_factory.mktemp("project")
    (path / ".fgraph").mkdir()
    made = Record(path, environment(tmp_path_factory.mktemp("environment")))
    for argv in SCRIPT:
        assert made.cli(*argv).status == 0
    return made


def call(id_: int, name: str, arguments: dict[str, object]) -> dict[str, object]:
    """A tools/call message of the id, with the arguments given."""
    return {
        "jsonrpc": "2.0",
        "id": id_,
        "method": "tools/call",
        "params": {"name": name, "arguments": arguments},
    }


def messages(record: Path) -> str:
    """The messages of the session, one JSON a line, in the order sent."""
    directory = str(record)
    sent: Sequence[dict[str, Any]] = (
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
        {"jsonrpc": "2.0", "id": 1, "method": "tools/list"},
        call(
            2,
            "note",
            {
                "directory": directory,
                "id": "S-0001",
                "kind": "decision",
                "text": "keep one file per item",
                "mark": "standing",
                "about": ["gate"],
                "governs": ["src/gate.py"],
                "supersedes": ["S-0001#1"],
            },
        ),
        call(
            3,
            "note",
            {
                "directory": directory,
                "id": "S-0001",
                "kind": "finding",
                "text": "is the queue one file too",
                "mark": "open",
            },
        ),
        call(
            4,
            "note",
            {
                "directory": directory,
                "id": "S-0001",
                "kind": "finding",
                "text": "a text",
                "mark": "settled",
            },
        ),
    )
    return "".join(json.dumps(message) + "\n" for message in sent)


@pytest.fixture(scope="module")
def session(record: Record) -> Outcome:
    done = subprocess.run(
        [sys.executable, "-m", "flowgraph.cli", "mcp"],
        cwd=record.path,
        env=record.environ,
        input=messages(record.path),
        capture_output=True,
        text=True,
        timeout=60,
    )
    return Outcome(done.returncode, done.stdout, done.stderr)


def parsed(line: str) -> dict[str, Any]:
    """The JSON object of the line, or an empty one when it is none."""
    try:
        message = json.loads(line)
    except json.JSONDecodeError:
        return {}
    return message if isinstance(message, dict) else {}


def replies(session: Outcome) -> dict[Any, dict[str, Any]]:
    """The replies of the server by the id they answer."""
    return {message.get("id"): message for message in map(parsed, session.out.splitlines())}


def result(session: Outcome, id_: Any) -> dict[str, Any]:
    """The result of the reply under that id, or an empty one."""
    return replies(session).get(id_, {}).get("result", {})


def listed(session: Outcome, name: str) -> dict[str, Any]:
    """The tool of that name as tools/list gives it, or an empty one."""
    tools = result(session, 1).get("tools", [])
    return next((tool for tool in tools if tool.get("name") == name), {})


def line(record: Record, text: str) -> dict[str, Any]:
    """The knowledge line of that text in fgraph knowledge --format json, or an empty one."""
    lines = json.loads(record.cli("knowledge", "--format", "json").out)["lines"]
    return next((entry for entry in lines if entry.get("text") == text), {})


@XFAIL
def test_the_note_tool_lists_the_four_options(session: Outcome) -> None:
    properties = listed(session, "note").get("inputSchema", {}).get("properties", {})
    assert {"mark", "about", "governs", "supersedes"} <= set(properties)


def test_the_note_tool_requires_its_directory_id_kind_and_text(session: Outcome) -> None:
    schema = listed(session, "note").get("inputSchema", {})
    assert schema.get("required") == ["directory", "id", "kind", "text"]


@XFAIL
def test_the_reply_of_a_standing_decision_is_what_the_command_prints(session: Outcome) -> None:
    assert result(session, 2).get("content") == [{"type": "text", "text": "noted S-0001\n"}]


@XFAIL
def test_a_decision_kept_standing_is_read_back_standing(session: Outcome, record: Record) -> None:
    assert line(record, "keep one file per item").get("mark") == "standing"


@XFAIL
def test_a_decision_kept_about_a_term_is_read_back_about_it(
    session: Outcome, record: Record
) -> None:
    assert line(record, "keep one file per item").get("about") == ["gate"]


@XFAIL
def test_a_decision_governing_a_file_is_read_back_governing_it(
    session: Outcome, record: Record
) -> None:
    assert line(record, "keep one file per item").get("governs") == ["src/gate.py"]


@XFAIL
def test_a_decision_superseding_a_line_is_read_back_superseding_it(
    session: Outcome, record: Record
) -> None:
    assert line(record, "keep one file per item").get("supersedes") == ["S-0001#1"]


@XFAIL
def test_a_finding_kept_open_is_read_back_open(session: Outcome, record: Record) -> None:
    assert line(record, "is the queue one file too").get("mark") == "open"


@XFAIL
def test_a_mark_that_is_neither_is_refused_naming_both(session: Outcome) -> None:
    assert result(session, 4).get("content") == [{"type": "text", "text": REFUSED}]


def test_the_session_exits_with_zero(session: Outcome) -> None:
    assert session.status == 0


def test_a_refused_call_keeps_no_line(session: Outcome, record: Record) -> None:
    assert line(record, "a text") == {}
