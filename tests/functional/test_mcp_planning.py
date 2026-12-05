"""The criterion of S-0185: a coordinator files a plan through fgraph mcp tools, with no shell.

Run end to end as a real process, `fgraph mcp`, given on its stdin the messages of an agent session
shaped as those of tests/functional/test_mcp_reads.py. Two records hold the same plan: filed, which
the session writes, and twin, which the command line writes with the same moves, so every
expectation is what fgraph prints.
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

# Each move: the tool, its arguments without the directory, and the argv of the same move.
MOVES: Sequence[tuple[str, dict[str, object], Sequence[str]]] = (
    (
        "add_term",
        {"name": "gate", "means": "a check before a landing"},
        ("add", "term", "gate", "--means", "a check before a landing"),
    ),
    (
        "add_feature",
        {"title": "a feature title", "criterion": ["a developer sees it"], "about": ["gate"]},
        (
            "add",
            "feature",
            "a feature title",
            "--criterion",
            "a developer sees it",
            "--about",
            "gate",
        ),
    ),
    (
        "add_story",
        {
            "title": "the first story",
            "given": "a state",
            "when": "an action",
            "then": "another",
            "parent": "F-0001",
            "realizes": "1",
            "complexity": "low",
            "about": ["gate"],
        },
        (
            "add",
            "story",
            "the first story",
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
            "--complexity",
            "low",
            "--about",
            "gate",
        ),
    ),
    (
        "add_upkeep",
        {
            "title": "an upkeep title",
            "given": "a state",
            "when": "an action",
            "then": "it holds",
            "about": ["gate"],
        },
        (
            "add",
            "upkeep",
            "an upkeep title",
            "--given",
            "a state",
            "--when",
            "an action",
            "--then",
            "it holds",
            "--about",
            "gate",
        ),
    ),
    (
        "add_bug",
        {
            "title": "a bug title",
            "observed": "it fails",
            "expected": "it holds",
            "about": ["gate"],
        },
        (
            "add",
            "bug",
            "a bug title",
            "--observed",
            "it fails",
            "--expected",
            "it holds",
            "--about",
            "gate",
        ),
    ),
    (
        "add_spike",
        {"title": "a spike title", "hypothesis": "Can one file hold it?", "about": ["gate"]},
        (
            "add",
            "spike",
            "a spike title",
            "--hypothesis",
            "Can one file hold it?",
            "--about",
            "gate",
        ),
    ),
    (
        "add_task",
        {"title": "a task title", "parent": "S-0001", "output": "changed: gate.py"},
        ("add", "task", "a task title", "--parent", "S-0001", "--output", "changed: gate.py"),
    ),
    (
        "add_story",
        {
            "title": "the second story",
            "given": "a state",
            "when": "an action",
            "then": "another",
            "about": ["gate"],
        },
        (
            "add",
            "story",
            "the second story",
            "--given",
            "a state",
            "--when",
            "an action",
            "--then",
            "another",
            "--about",
            "gate",
        ),
    ),
    (
        "amend",
        {"id": "S-0002", "title": "the second story renamed"},
        ("amend", "S-0002", "--title", "the second story renamed"),
    ),
    ("reorder", {"id": "S-0002", "before": "U-0001"}, ("reorder", "S-0002", "--before", "U-0001")),
    (
        "remove",
        {"id": "B-0001", "reason": "not a bug"},
        ("remove", "B-0001", "--reason", "not a bug"),
    ),
)
TOOLS = [
    "add_feature",
    "add_story",
    "add_upkeep",
    "add_bug",
    "add_spike",
    "add_task",
    "add_term",
    "amend",
    "remove",
    "reorder",
]
FIRST_CALL = 2
REMOVE_MISSING = ("remove", "S-0009", "--reason", "gone")
STATUS = ("status", "--format", "json")
# Each item the plan files is shown one by one and compared, never the status of the whole record,
# because created is kept to the second: two records filed with the same moves list their
# Backlog in an order that depends on where the seconds of created fall (B-0066).
ITEMS = ("F-0001", "S-0001", "S-0002", "U-0001", "B-0001", "Q-0001")
NO_GIVEN_ID = FIRST_CALL + len(MOVES) + 1
REMOVE_MISSING_ID = FIRST_CALL + len(MOVES)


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


def empty_record(tmp_path_factory: pytest.TempPathFactory, name: str) -> Record:
    """A plain temporary directory holding .fgraph/, the development off, no git."""
    path = tmp_path_factory.mktemp(name)
    (path / ".fgraph").mkdir()
    return Record(path, environment(tmp_path_factory.mktemp(f"{name}-environment")))


@pytest.fixture(scope="module")
def filed(tmp_path_factory: pytest.TempPathFactory) -> Record:
    return empty_record(tmp_path_factory, "filed")


@pytest.fixture(scope="module")
def twin(tmp_path_factory: pytest.TempPathFactory) -> Record:
    return empty_record(tmp_path_factory, "twin")


@pytest.fixture(scope="module")
def printed(twin: Record) -> list[Outcome]:
    """What each argv of MOVES printed on the command line, in order."""
    return [twin.cli(*argv) for _, _, argv in MOVES]


@pytest.fixture(scope="module")
def refused(twin: Record, printed: list[Outcome]) -> Outcome:
    """What remove S-0009 printed on the command line, after the moves."""
    assert len(printed) == len(MOVES)
    return twin.cli(*REMOVE_MISSING)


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
    moves = [
        call(FIRST_CALL + place, name, {"directory": directory, **arguments})
        for place, (name, arguments, _) in enumerate(MOVES)
    ]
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
        *moves,
        call(
            REMOVE_MISSING_ID, "remove", {"directory": directory, "id": "S-0009", "reason": "gone"}
        ),
        call(NO_GIVEN_ID, "add_story", {"directory": directory, "title": "no criterion"}),
    )
    return "".join(json.dumps(message) + "\n" for message in sent)


@pytest.fixture(scope="module")
def session(filed: Record) -> Outcome:
    done = subprocess.run(
        [sys.executable, "-m", "flowgraph.cli", "mcp"],
        cwd=filed.path,
        env=filed.environ,
        input=messages(filed.path),
        capture_output=True,
        text=True,
        timeout=120,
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


def test_the_ten_planning_tools_are_listed(session: Outcome) -> None:
    names = [tool.get("name") for tool in result(session, 1).get("tools", [])]
    assert sorted(name for name in names if name in TOOLS) == sorted(TOOLS)


@pytest.mark.parametrize("place", range(len(MOVES)), ids=[name for name, _, _ in MOVES])
def test_the_call_gives_what_the_command_prints(
    session: Outcome, printed: list[Outcome], place: int
) -> None:
    expected = [{"type": "text", "text": printed[place].out}]
    assert result(session, FIRST_CALL + place).get("content") == expected


def test_the_plan_filed_by_the_session_is_the_plan_filed_on_the_command_line(
    session: Outcome, filed: Record, twin: Record, printed: list[Outcome]
) -> None:
    assert session.status == 0 and len(printed) == len(MOVES)
    shown = [("show", item, "--format", "json") for item in ITEMS]
    assert [filed.cli(*argv).out for argv in shown] == [twin.cli(*argv).out for argv in shown]


def test_a_remove_of_a_missing_item_is_a_tool_error(session: Outcome) -> None:
    assert result(session, REMOVE_MISSING_ID).get("isError") is True


def test_a_remove_of_a_missing_item_gives_the_one_line_of_the_refusal(
    session: Outcome, refused: Outcome
) -> None:
    line = refused.err.splitlines()[-1]
    assert result(session, REMOVE_MISSING_ID).get("content") == [{"type": "text", "text": line}]


def test_an_add_story_with_no_given_is_refused_in_one_line(session: Outcome) -> None:
    expected = "the arguments of add_story are refused: given: Field required"
    assert result(session, NO_GIVEN_ID).get("content") == [{"type": "text", "text": expected}]


@pytest.mark.parametrize("name", TOOLS)
def test_the_tool_requires_the_directory(session: Outcome, name: str) -> None:
    required = listed(session, name).get("inputSchema", {}).get("required", [])
    assert "directory" in required


@pytest.mark.parametrize("place", range(len(MOVES)), ids=[name for name, _, _ in MOVES])
def test_the_command_of_the_move_exits_with_zero(printed: list[Outcome], place: int) -> None:
    assert printed[place].status == 0


def test_the_twin_holds_a_plan(twin: Record, printed: list[Outcome]) -> None:
    assert len(printed) == len(MOVES)
    assert "the second story renamed" in twin.cli(*STATUS).out


def test_the_session_exits_with_zero(session: Outcome) -> None:
    assert session.status == 0
