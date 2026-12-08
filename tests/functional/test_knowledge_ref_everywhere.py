"""The criterion of S-0234: every knowledge line of the JSON of brief, show and about holds its ref.

Run end to end as real processes -- the command and `fgraph mcp` -- on a record holding a Story
under a Feature, each with knowledge lines, the Feature with a standing line that governs a file
a Task of the Story names. The messages of the session are shaped as those of
tests/functional/test_mcp_reads.py, which the standing line B-0091#3 governs.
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
    ("add", "feature", "the feature title", "--criterion", "what the user sees"),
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
        "--parent",
        "F-0001",
        "--realizes",
        "1",
    ),
    ("add", "task", "a task title", "--parent", "S-0001", "--output", "changed: src/gate.py"),
    ("note", "S-0001", "--finding", "one learned"),
    ("note", "S-0001", "--finding", "two learned"),
    ("note", "F-0001", "--finding", "the feature learned"),
    (
        *("note", "F-0001", "--decision", "keep one gate", "--mark", "standing"),
        *("--governs", "src/gate.py"),
    ),
)
IDS = {"brief": 1, "show": 2, "about": 3}
COMMANDS = {name: (name, "S-0001", "--format", "json") for name in IDS}
# The place in the document of the lines of each answer, the refs each is expected to hold.
LINES = {
    "own lines of the brief": ("brief", ("knowledge",), ["S-0001#1", "S-0001#2"]),
    "feature lines of the brief": ("brief", ("feature", "knowledge"), ["F-0001#1", "F-0001#2"]),
    "governing lines of the brief": ("brief", ("governed_by",), ["F-0001#2"]),
    "lines of show": ("show", ("knowledge",), ["S-0001#1", "S-0001#2"]),
    "lines of about": ("about", ("knowledge",), ["S-0001#1", "S-0001#2"]),
}


@dataclass(frozen=True)
class Record:
    """A directory holding a record, and the environment fgraph is run with there."""

    path: Path
    environ: dict[str, str]

    def run(self, *argv: str, stdin: str = "") -> Outcome:
        done = subprocess.run(
            [sys.executable, "-m", "flowgraph.cli", *argv],
            cwd=self.path,
            env=self.environ,
            input=stdin,
            capture_output=True,
            text=True,
            timeout=60,
        )
        return Outcome(done.returncode, done.stdout, done.stderr)


@pytest.fixture(scope="module")
def record(tmp_path_factory: pytest.TempPathFactory) -> Record:
    path = tmp_path_factory.mktemp("project")
    (path / ".fgraph").mkdir()
    empty = tmp_path_factory.mktemp("environment") / "gitconfig"
    empty.write_text("")
    environ = {**os.environ, "GIT_CONFIG_GLOBAL": str(empty), "GIT_CONFIG_NOSYSTEM": "1"}
    made = Record(path, environ)
    for argv in SCRIPT:
        assert made.run(*argv).status == 0
    return made


def messages(record: Record) -> str:
    """The messages of the session, one JSON a line: the handshake, then the three calls."""
    init = {
        "jsonrpc": "2.0",
        "id": 0,
        "method": "initialize",
        "params": {
            "protocolVersion": "2025-11-25",
            "capabilities": {},
            "clientInfo": {"name": "a-client", "version": "1"},
        },
    }
    sent: list[dict[str, Any]] = [
        init,
        {"jsonrpc": "2.0", "method": "notifications/initialized"},
        *(
            {
                "jsonrpc": "2.0",
                "id": id_,
                "method": "tools/call",
                "params": {
                    "name": name,
                    "arguments": {"directory": str(record.path), "id": "S-0001"},
                },
            }
            for name, id_ in IDS.items()
        ),
    ]
    return "".join(json.dumps(message) + "\n" for message in sent)


@pytest.fixture(scope="module")
def session(record: Record) -> dict[int, dict[str, Any]]:
    """The replies of one session of the tools, by the id they answer."""
    out = record.run("mcp", stdin=messages(record)).out
    return {reply.get("id"): reply for reply in map(json.loads, out.splitlines())}


def at(document: Any, path: Sequence[str]) -> Any:
    """The part of the document under the keys of the path."""
    for key in path:
        document = document[key]
    return document


@pytest.mark.parametrize("place", list(LINES))
def test_the_command_lists_the_ref_of_each_line(record: Record, place: str) -> None:
    name, path, refs = LINES[place]
    document = json.loads(record.run(*COMMANDS[name]).out)
    assert [line["ref"] for line in at(document, path)] == refs


@pytest.mark.parametrize("place", list(LINES))
def test_the_tool_lists_the_ref_of_each_line(
    session: dict[int, dict[str, Any]], place: str
) -> None:
    name, path, refs = LINES[place]
    document = json.loads(session[IDS[name]]["result"]["content"][0]["text"])
    assert [line["ref"] for line in at(document, path)] == refs
