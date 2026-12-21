"""The criterion of B-0245 through the server: amend takes no criterion a Backlog Story realizes.

Run in process, `fgraph mcp`, on a record in a temporary directory: the refusal of the tool is an
error whose text is the last line the command prints, and the refused amend writes nothing.
"""

from pathlib import Path

import pytest

from tests.functional.command import Outcome, Session, fgraph, runs

pytestmark = pytest.mark.functional

CRITERION = ("--given", "a state", "--when", "an action", "--then", "another")
ADD_FEATURE = ["add", "feature", "a shop", "--criterion", "a price", "--criterion", "a payment"]
ADD_PAY = ["add", "story", "Pay", *CRITERION, "--parent", "F-0001", "--realizes", "2"]
AMEND_BACKLOG = ["amend", "F-0001", "--criterion", "a price"]
REFUSAL = (
    "fgraph: error: F-0001 cannot change its criteria: S-0001 is in backlog for criterion 2,"
    " a payment -- point it at another criterion first"
)
PAY_LINE = "  2  not met  a payment  S-0001\n"


@pytest.fixture
def path(tmp_path: Path) -> Path:
    """The record: a Feature of two criteria and a backlog Story that realizes the second."""
    record = tmp_path / "record"
    record.mkdir()
    runs(record, ADD_FEATURE, ADD_PAY)
    return record


@pytest.fixture
def reply(path: Path) -> dict:
    """The reply of the tool to the amend that takes the second criterion away."""
    session = Session(path)
    return session.request(
        "tools/call",
        {
            "name": "amend",
            "arguments": {"directory": str(path), "id": "F-0001", "criterion": ["a price"]},
        },
    )


@pytest.fixture
def cli(tmp_path: Path) -> Outcome:
    """The same amend run as the command, on a record of its own, for the line it prints."""
    record = tmp_path / "cli"
    record.mkdir()
    runs(record, ADD_FEATURE, ADD_PAY)
    return fgraph(AMEND_BACKLOG, record)


def text(reply: dict) -> str:
    """The text of every item of the content of a tool reply, joined."""
    return "".join(item["text"] for item in reply["result"]["content"])


def test_the_refusal_is_a_tool_error(reply: dict) -> None:
    assert reply["result"].get("isError") is True


def test_the_refusal_names_the_story_in_backlog(reply: dict) -> None:
    assert text(reply) == REFUSAL


def test_the_tool_answers_the_line_the_command_prints(reply: dict, cli: Outcome) -> None:
    assert text(reply) == cli.err.splitlines()[-1]


def test_the_refused_amend_writes_nothing(reply: dict, path: Path) -> None:
    assert PAY_LINE in fgraph(["show", "F-0001"], path).out
