"""The criterion of S-0225 on the tool: an agent asks terms for two named terms and gets their JSON.

Run end to end as a real process, `fgraph mcp`, given on its stdin the messages of an agent session
on a record holding three terms. Each answer is set against what `fgraph terms --format json`
prints on the same record.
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

from tests.functional.command import Outcome

pytestmark = pytest.mark.functional

SCRIPT: Sequence[Sequence[str]] = (
    ("add", "term", "lane", "--means", "one work item in its own worktree"),
    ("add", "term", "gate", "--means", "a check before a landing"),
    ("add", "term", "churn", "--means", "a customer who left"),
)
NAMED = ["lane", "gate"]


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


def call(id_: int, arguments: dict[str, object]) -> dict[str, object]:
    """A tools/call message of the tool terms, with the id and the arguments given."""
    return {
        "jsonrpc": "2.0",
        "id": id_,
        "method": "tools/call",
        "params": {"name": "terms", "arguments": arguments},
    }


def messages(directory: str) -> str:
    """The messages of the session, one JSON a line, in the order sent."""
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
        call(2, {"directory": directory, "names": NAMED}),
        call(3, {"directory": directory, "names": ["gate", "nope"]}),
        call(4, {"directory": directory}),
    )
    return "".join(json.dumps(message) + "\n" for message in sent)


@pytest.fixture(scope="module")
def session(record: Record) -> Outcome:
    done = subprocess.run(
        [sys.executable, "-m", "flowgraph.cli", "mcp"],
        cwd=record.path,
        env=record.environ,
        input=messages(str(record.path)),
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


def reply(session: Outcome, id_: int) -> dict[str, Any]:
    """The reply the server sent under that id, or an empty one."""
    replies = {message.get("id"): message for message in map(parsed, session.out.splitlines())}
    return replies.get(id_, {})


def text(session: Outcome, id_: int) -> str:
    """The text the tool call under that id answered with, or an empty one."""
    content = reply(session, id_).get("result", {}).get("content", [])
    return content[0].get("text", "") if content else ""


def test_terms_with_names_answers_what_fgraph_terms_json_prints_for_them(
    record: Record, session: Outcome
) -> None:
    assert text(session, 2) == record.cli("terms", "--format", "json", *NAMED).out


def test_terms_without_names_answers_the_whole_list(record: Record, session: Outcome) -> None:
    assert text(session, 4) == record.cli("terms", "--format", "json").out


def test_a_name_that_is_no_term_is_a_tool_error_naming_it(session: Outcome) -> None:
    refused = reply(session, 3).get("result", {})
    assert (refused.get("isError"), "nope" in text(session, 3)) == (True, True)
