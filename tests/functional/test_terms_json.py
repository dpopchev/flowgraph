"""The criterion of S-0211: a session reads the terms with their relations as one JSON list.

Run end to end as real processes: `fgraph terms --format json` and `fgraph mcp`, the tool terms,
on a record holding the terms invoice and credit-note, credit-note being a kind of invoice.
"""

import json
import os
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import pytest

pytestmark = pytest.mark.functional

RED_COMMAND = pytest.mark.xfail(strict=True, reason="S-0211: fgraph terms --format json")
RED_TOOL = pytest.mark.xfail(strict=True, reason="S-0211: the tool terms gives the JSON list")

SCRIPT = (
    ("add", "term", "invoice", "--means", "a bill issued to a customer for goods or services"),
    ("add", "term", "credit-note", "--means", "an invoice that refunds an earlier one"),
    ("relate", "credit-note", "is-a", "invoice"),
)
LISTED = [
    {
        "name": "credit-note",
        "means": "an invoice that refunds an earlier one",
        "is_a": ["invoice"],
        "part_of": [],
    },
    {
        "name": "invoice",
        "means": "a bill issued to a customer for goods or services",
        "is_a": [],
        "part_of": [],
    },
]
TEXT = (
    "project (2)\n"
    "  credit-note  an invoice that refunds an earlier one\n"
    "  invoice  a bill issued to a customer for goods or services\n"
)
REFUSAL = "fgraph: error: --format 'xml' is not text or json, the two formats of terms"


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


def made(tmp_path_factory: pytest.TempPathFactory, script: tuple[tuple[str, ...], ...]) -> Record:
    """A record in a plain temporary directory, each command of the script asserted to exit 0."""
    path = tmp_path_factory.mktemp("project")
    (path / ".fgraph").mkdir()
    record = Record(path, environment(tmp_path_factory.mktemp("environment")))
    for argv in script:
        assert record.cli(*argv).status == 0
    return record


@pytest.fixture(scope="module")
def record(tmp_path_factory: pytest.TempPathFactory) -> Record:
    return made(tmp_path_factory, SCRIPT)


@pytest.fixture(scope="module")
def empty(tmp_path_factory: pytest.TempPathFactory) -> Record:
    return made(tmp_path_factory, ())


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
    sent: tuple[dict[str, Any], ...] = (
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
        call(1, "terms", {"directory": str(record)}),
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


def parsed(line: str) -> Any:
    """The JSON of the line, or None when it is none."""
    try:
        return json.loads(line)
    except json.JSONDecodeError:
        return None


def replies(session: Outcome) -> dict[Any, dict[str, Any]]:
    """The replies of the server by the id they answer."""
    found = (parsed(line) for line in session.out.splitlines())
    return {message.get("id"): message for message in found if isinstance(message, dict)}


def result(session: Outcome, id_: Any) -> dict[str, Any]:
    """The result of the reply under that id, or an empty one."""
    return replies(session).get(id_, {}).get("result", {})


@RED_COMMAND
def test_the_command_prints_the_list_of_terms(record: Record) -> None:
    assert parsed(record.cli("terms", "--format", "json").out) == LISTED


@RED_COMMAND
def test_the_command_exits_with_zero_for_json(record: Record) -> None:
    assert record.cli("terms", "--format", "json").status == 0


@RED_COMMAND
def test_a_record_with_no_term_prints_an_empty_list(empty: Record) -> None:
    assert parsed(empty.cli("terms", "--format", "json").out) == []


@RED_COMMAND
def test_another_format_is_refused_in_one_line(record: Record) -> None:
    refused = record.cli("terms", "--format", "xml")
    assert (refused.status, refused.err.splitlines()[-1:]) == (2, [REFUSAL])


@RED_TOOL
def test_the_tool_terms_gives_the_same_json(session: Outcome, record: Record) -> None:
    text = record.cli("terms", "--format", "json").out
    assert result(session, 1).get("content", [{}])[0].get("text") == text


def test_the_text_of_fgraph_terms_is_unchanged(record: Record) -> None:
    assert record.cli("terms").out == TEXT


def test_the_session_exits_with_zero(session: Outcome) -> None:
    assert session.status == 0
