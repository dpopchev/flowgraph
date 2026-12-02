"""The criterion of S-0187: an agent session lists the terms as a tool and relates one to another.

Run end to end as a real process, `fgraph mcp`, given on its stdin the messages of an agent session
on a record holding two terms and a Story about one of them. The relation is read back through the
tool about of both terms. The red tests are strict xfails until the tools terms and relate exist.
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

XFAIL = pytest.mark.xfail(strict=True, reason="S-0187: fgraph mcp serves no terms and no relate")

SCRIPT: Sequence[Sequence[str]] = (
    ("add", "term", "gate", "--means", "a check before a landing"),
    ("add", "term", "lane", "--means", "one work item in its own worktree"),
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
        "--about",
        "gate",
    ),
)
RELATED = "related gate part-of lane\n"
REFUSED_ARGUMENTS = "the arguments of relate are refused: second: Field required"
REQUIRED = {"terms": ["directory"], "relate": ["directory", "first", "kind", "second"]}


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


def relation(directory: str, kind: str, second: str) -> dict[str, object]:
    """The arguments of a relate of gate to the second term, of the kind given."""
    return {"directory": directory, "first": "gate", "kind": kind, "second": second}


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
        call(2, "terms", {"directory": directory}),
        call(3, "relate", relation(directory, "part-of", "lane")),
        call(4, "about", {"directory": directory, "id": "gate"}),
        call(5, "about", {"directory": directory, "id": "lane"}),
        call(6, "relate", relation(directory, "owns", "lane")),
        call(7, "relate", {"directory": directory, "first": "gate", "kind": "part-of"}),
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


def document(session: Outcome, id_: Any) -> dict[str, Any]:
    """The JSON object the text of the reply under that id holds, or an empty one."""
    content = result(session, id_).get("content", [])
    return parsed(content[0].get("text", "")) if content else {}


def listed(session: Outcome, name: str) -> dict[str, Any]:
    """The tool of that name as tools/list gives it, or an empty one."""
    tools = result(session, 1).get("tools", [])
    return next((tool for tool in tools if tool.get("name") == name), {})


@XFAIL
def test_terms_and_relate_are_listed_as_tools(session: Outcome) -> None:
    names = [tool.get("name") for tool in result(session, 1).get("tools", [])]
    assert {"terms", "relate"} <= set(names)


@XFAIL
@pytest.mark.parametrize("name", list(REQUIRED))
def test_the_tool_requires_its_arguments(session: Outcome, name: str) -> None:
    assert listed(session, name).get("inputSchema", {}).get("required") == REQUIRED[name]


@XFAIL
def test_terms_gives_what_fgraph_terms_prints(session: Outcome, record: Record) -> None:
    text = record.cli("terms").out
    assert result(session, 2).get("content") == [{"type": "text", "text": text}]


@XFAIL
def test_relate_answers_with_the_line_of_the_command(session: Outcome) -> None:
    assert result(session, 3).get("content") == [{"type": "text", "text": RELATED}]


@XFAIL
def test_the_relation_is_read_back_through_about_of_the_part(session: Outcome) -> None:
    assert document(session, 4).get("part_of") == ["lane"]


@XFAIL
def test_the_relation_is_read_back_through_about_of_the_whole(session: Outcome) -> None:
    assert document(session, 5).get("parts") == ["gate"]


@XFAIL
def test_a_relation_fgraph_refuses_is_a_tool_error(session: Outcome) -> None:
    assert result(session, 6).get("isError") is True


@XFAIL
def test_a_refused_relation_gives_the_one_line_of_the_refusal(
    session: Outcome, record: Record
) -> None:
    refusal = record.cli("relate", "gate", "owns", "lane").err.splitlines()[-1]
    assert result(session, 6).get("content") == [{"type": "text", "text": refusal}]


@XFAIL
def test_relate_without_its_second_term_is_refused_naming_it(session: Outcome) -> None:
    assert result(session, 7).get("content") == [{"type": "text", "text": REFUSED_ARGUMENTS}]


def test_terms_exits_with_zero(record: Record) -> None:
    assert record.cli("terms").status == 0


def test_terms_names_the_first_term(record: Record) -> None:
    assert "gate" in record.cli("terms").out


def test_terms_names_the_second_term(record: Record) -> None:
    assert "lane" in record.cli("terms").out


def test_a_refused_relation_exits_with_two(record: Record) -> None:
    assert record.cli("relate", "gate", "owns", "lane").status == 2


def test_the_session_exits_with_zero(session: Outcome) -> None:
    assert session.status == 0
