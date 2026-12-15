"""The tool complete refuses the answer accepted of a Risk: the developer gives it on the command line."""

import json
from typing import Any

import pytest

from flowgraph.mcp.moves import MOVE_TOOLS
from flowgraph.mcp.protocol import replied
from flowgraph.mcp.tools import Command, Ran, Tool, ToolArgumentsError, command_of

pytestmark = pytest.mark.view

DIRECTORY = "/src/project"
REFUSED = (
    "refused: the answer accepted is the developer's to give; "
    "run `fgraph complete R-0001 --answer accepted --decision TEXT` yourself"
)


def complete() -> Tool[Any]:
    """The tool complete."""
    return next(each for each in MOVE_TOOLS if each.name == "complete")


def arguments(answer: str, id_: str = "R-0001") -> dict[str, str]:
    """The arguments of a complete of that item with that answer."""
    return {"directory": DIRECTORY, "id": id_, "decision": "kept", "answer": answer}


def test_the_answer_accepted_is_refused_naming_the_command_the_developer_types() -> None:
    with pytest.raises(ToolArgumentsError) as refused:
        command_of(complete(), arguments("accepted"))
    assert str(refused.value) == REFUSED


@pytest.mark.parametrize("id_", ["r-1", "r1", "R-1", "R1", "R-0001"])
def test_the_answer_accepted_is_refused_of_every_spelling_of_the_id_of_a_risk(id_: str) -> None:
    with pytest.raises(ToolArgumentsError) as refused:
        command_of(complete(), arguments("accepted", id_))
    assert str(refused.value) == REFUSED.replace("R-0001", id_)


@pytest.mark.parametrize("answer", ["resolved", "mitigated", "occurred", "yes", "no", "Accepted"])
def test_any_other_answer_of_a_risk_is_given_to_the_command(answer: str) -> None:
    argv = command_of(complete(), arguments(answer)).argv
    assert argv == ["complete", "R-0001", "--decision=kept", f"--answer={answer}"]


@pytest.mark.parametrize("id_", ["S-0001", "B-0002", "Q-0003", "F-0004"])
def test_the_answer_accepted_of_an_item_that_is_no_risk_is_given_to_the_command(id_: str) -> None:
    argv = command_of(complete(), arguments("accepted", id_)).argv
    assert argv == ["complete", id_, "--decision=kept", "--answer=accepted"]


def test_a_call_with_the_answer_accepted_of_a_risk_is_a_tool_error_and_runs_nothing() -> None:
    run: list[Command] = []

    def run_command(command: Command) -> Ran:
        run.append(command)
        return Ran(0, "completed R-0001\n", "")

    call = {"name": "complete", "arguments": arguments("accepted")}
    message = {"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": call}
    line = replied(json.dumps(message), (complete(),), run_command, "1", lambda: "1")
    result = json.loads(line or "null")["result"]
    assert (result["isError"], result["content"][0]["text"], run) == (True, REFUSED, [])
