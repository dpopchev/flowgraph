"""The criterion of S-0309: fgraph knowledge --side lists the lines of one side alone.

Run end to end through `run` on the files of a record in a temporary directory; no git is opened.
The seven tests marked xfail fail until the option exists.
"""

import json
from pathlib import Path

import pytest

from tests.functional.command import fgraph, mcp_session

pytestmark = pytest.mark.functional

ADD_STORY = ["add", "story", "a title", "--given", "a", "--when", "b", "--then", "c"]
ADD_TASK = ["add", "task", "a task title", "--parent", "S-0001", "--output", "an output"]
RECORD = (
    ADD_STORY,
    ADD_TASK,
    ["start", "S-0001"],
    ["start", "T-0001"],
    ["note", "S-0001", "--finding", "the queue is one file", "--side", "project"],
    ["note", "S-0001", "--finding", "the lane lists its tasks", "--side", "process"],
    ["note", "S-0001", "--finding", "the line has no side"],
)
FIRST = "the queue is one file"
SECOND = "the lane lists its tasks"
THIRD = "the line has no side"
NOT_YET = pytest.mark.xfail(strict=True, reason="the option --side is not there yet")


@pytest.fixture
def record(tmp_path: Path) -> Path:
    """A record whose S-0001 holds a line of the project, one of the process and one of none."""
    for argv in RECORD:
        outcome = fgraph(argv, tmp_path)
        assert outcome.status == 0, outcome.err
    return tmp_path


def texts_of(argv: list[str], record: Path) -> list[str]:
    """The text of each JSON line fgraph prints for the arguments."""
    return [line["text"] for line in json.loads(fgraph(argv, record).out)["lines"]]


def test_knowledge_with_no_side_lists_every_line(record: Path) -> None:
    assert set(texts_of(["knowledge", "--format", "json"], record)) == {FIRST, SECOND, THIRD}


@NOT_YET
def test_side_project_lists_the_line_of_the_project_and_none_of_the_process(record: Path) -> None:
    out = fgraph(["knowledge", "--side", "project"], record).out
    assert (FIRST in out, SECOND in out) == (True, False)


@NOT_YET
def test_side_process_lists_the_line_of_the_process_and_none_of_the_project(record: Path) -> None:
    out = fgraph(["knowledge", "--side", "process"], record).out
    assert (SECOND in out, FIRST in out) == (True, False)


@NOT_YET
def test_side_narrows_the_json_as_it_narrows_the_text(record: Path) -> None:
    assert texts_of(["knowledge", "--side", "project", "--format", "json"], record) == [FIRST]


@NOT_YET
def test_a_line_placed_on_no_side_is_in_neither_list(record: Path) -> None:
    both = "".join(
        fgraph(["knowledge", "--side", side], record).out for side in ("project", "process")
    )
    assert (FIRST in both, SECOND in both, THIRD in both) == (True, True, False)


@NOT_YET
def test_side_with_no_line_of_it_says_so(tmp_path: Path) -> None:
    for argv in (*RECORD[:4], RECORD[5]):
        fgraph(argv, tmp_path)
    assert fgraph(["knowledge", "--side", "project"], tmp_path).out == (
        "no project knowledge lines in the record\n"
    )


@NOT_YET
def test_another_word_than_a_side_is_refused_with_the_choices_named(
    record: Path, capfd: pytest.CaptureFixture[str]
) -> None:
    outcome = fgraph(["knowledge", "--side", "nothing"], record)
    last = capfd.readouterr().err.splitlines()[-1]
    assert (outcome.status, "project" in last, "process" in last) == (2, True, True)


@NOT_YET
def test_the_tool_knowledge_given_a_side_lists_the_line_of_that_side_alone(record: Path) -> None:
    arguments = {"directory": str(record), "side": "project"}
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
            "params": {"name": "knowledge", "arguments": arguments},
        },
    ]
    out = mcp_session("".join(json.dumps(message) + "\n" for message in messages), record).out
    assert (FIRST in out, SECOND in out) == (True, False)
