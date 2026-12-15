"""The criterion of S-0312: a line noted with --side is kept, printed and refused as the side rules.

Run end to end through `run` on the files of a record in a temporary directory; no git is opened.
"""

import json
from pathlib import Path

import pytest

from tests.functional.command import fgraph, mcp_session

pytestmark = pytest.mark.functional

ADD_STORY = ["add", "story", "a title", "--given", "a", "--when", "b", "--then", "c"]
ADD_TASK = ["add", "task", "a task title", "--parent", "S-0001", "--output", "an output"]
RECORD = (ADD_STORY, ADD_TASK, ["start", "S-0001"], ["start", "T-0001"])
SIDED = ["note", "S-0001", "--finding", "the queue is one file", "--side", "project"]
PLAIN = ["note", "S-0001", "--finding", "the queue is one file"]


@pytest.fixture
def record(tmp_path: Path) -> Path:
    """A record whose started S-0001 holds the started T-0001."""
    for argv in RECORD:
        outcome = fgraph(argv, tmp_path)
        assert outcome.status == 0, outcome.err
    return tmp_path


def line_of_show(record: Path) -> dict[str, object]:
    """The JSON line of S-0001#1 as fgraph show prints it."""
    return json.loads(fgraph(["show", "S-0001#1", "--format", "json"], record).out)


def line_of_knowledge(record: Path) -> dict[str, object]:
    """The first JSON line fgraph knowledge prints."""
    return json.loads(fgraph(["knowledge", "--format", "json"], record).out)["lines"][0]


def test_show_ends_a_line_noted_with_a_side_with_the_side(record: Path) -> None:
    fgraph(SIDED, record)
    assert fgraph(["show", "S-0001"], record).out.endswith(
        "  finding  2026-01-01 UTC  S-0001#1  the queue is one file  (side project)\n"
    )


def test_knowledge_ends_a_line_noted_with_a_side_with_the_side(record: Path) -> None:
    fgraph(SIDED, record)
    assert fgraph(["knowledge"], record).out.endswith("the queue is one file  (side project)\n")


def test_show_holds_the_side_of_a_line_in_its_json(record: Path) -> None:
    fgraph(SIDED, record)
    assert line_of_show(record)["side"] == "project"


def test_knowledge_holds_the_side_of_a_line_in_its_json(record: Path) -> None:
    fgraph(SIDED, record)
    assert line_of_knowledge(record)["side"] == "project"


def test_show_holds_no_side_of_a_line_noted_without_one_as_null_in_its_json(record: Path) -> None:
    fgraph(PLAIN, record)
    assert line_of_show(record)["side"] is None


def test_knowledge_holds_no_side_of_a_line_noted_without_one_as_null_in_its_json(
    record: Path,
) -> None:
    fgraph(PLAIN, record)
    assert line_of_knowledge(record)["side"] is None


def test_a_line_noted_with_no_side_ends_as_before(record: Path) -> None:
    fgraph(PLAIN, record)
    assert fgraph(["knowledge"], record).out == (
        "2026-01-01 UTC  finding  S-0001#1  the queue is one file\n"
    )


@pytest.mark.parametrize("kind", ["--decision", "--deviation"])
def test_a_decision_and_a_deviation_are_kept_with_their_side(record: Path, kind: str) -> None:
    fgraph(["note", "S-0001", kind, "a text", "--side", "process"], record)
    assert line_of_knowledge(record)["side"] == "process"


def test_another_word_than_a_side_is_refused_with_the_choices_named(
    record: Path, capfd: pytest.CaptureFixture[str]
) -> None:
    outcome = fgraph(["note", "S-0001", "--finding", "x", "--side", "nothing"], record)
    last = capfd.readouterr().err.splitlines()[-1]
    assert (outcome.status, "project" in last, "process" in last) == (2, True, True)


def test_another_word_than_a_side_keeps_no_line(record: Path) -> None:
    fgraph(["note", "S-0001", "--finding", "x", "--side", "nothing"], record)
    assert fgraph(["knowledge"], record).out == "no knowledge lines in the record\n"


def test_a_progress_line_given_a_side_is_refused_naming_its_option(record: Path) -> None:
    outcome = fgraph(["note", "S-0001", "--progress", "a text", "--side", "project"], record)
    assert (outcome.status, outcome.err.splitlines()[-1:]) == (
        2,
        ["fgraph: error: a progress line takes no --side: it is no knowledge line"],
    )


def test_the_tool_note_keeps_the_side_it_is_given(record: Path) -> None:
    arguments = {
        "directory": str(record),
        "id": "S-0001",
        "kind": "finding",
        "text": "a line",
        "side": "project",
    }
    messages = [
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
            "params": {"name": "note", "arguments": arguments},
        },
    ]
    mcp_session("".join(json.dumps(message) + "\n" for message in messages), record)
    assert line_of_knowledge(record)["side"] == "project"
