"""The guard of S-0275: add_bug and amend of fgraph mcp take the id of a failing test.

Served in process, `fgraph mcp`, on a record in a temporary directory: each call of a tool
answers as the command of the same name answers on that record, and steps beside test, or
neither, is refused with the command's last line.
"""

from typing import Any

import pytest

from tests.functional.command import Session, fgraph

pytestmark = pytest.mark.functional

BUG = {"title": "a bug title", "observed": "O", "expected": "E", "seen_on": "0.58.0"}
TEST = "tests/x.py::test_y"
AMENDED = "tests/x.py::test_z"
REFUSED_ARGV = ["add", "bug", "a bug title", "--observed", "O", "--expected", "E"]


def text(reply: dict[str, Any]) -> str:
    """The text of the first content of the result of the reply; empty when there is none."""
    content = reply.get("result", {}).get("content") or [{}]
    return content[0].get("text", "")


def call(session: Session, name: str, **arguments: Any) -> dict[str, Any]:
    """The reply to a call of the tool with those arguments."""
    return session.request("tools/call", {"name": name, "arguments": arguments})


@pytest.fixture(scope="module")
def served(tmp_path_factory: pytest.TempPathFactory) -> dict[str, Any]:
    """Each call of the tools in turn on one record: its reply by the step's name."""
    root = tmp_path_factory.mktemp("record")
    (root / ".fgraph").mkdir()
    tree = str(root)
    session = Session(root)
    session.request("initialize", {"protocolVersion": "2025-11-25", "capabilities": {}})
    session.send({"jsonrpc": "2.0", "method": "notifications/initialized"})
    step: dict[str, Any] = {"root": root}
    step["added"] = call(session, "add_bug", directory=tree, test=TEST, **BUG)
    step["amended"] = call(session, "amend", directory=tree, id="B-0001", test=AMENDED)
    step["shown"] = call(session, "show", directory=tree, id="B-0001")
    step["both"] = call(session, "add_bug", directory=tree, steps="fgraph init", test=TEST, **BUG)
    step["neither"] = call(session, "add_bug", directory=tree, **BUG)
    session.close()
    return step


def test_add_bug_with_a_test_answers_as_the_command(served: dict[str, Any]) -> None:
    assert text(served["added"]) == "added B-0001\n"


def test_amend_with_a_test_answers_as_the_command(served: dict[str, Any]) -> None:
    assert text(served["amended"]) == "amended B-0001\n"


def test_show_after_amend_holds_the_amended_test(served: dict[str, Any]) -> None:
    shown = fgraph(["show", "B-0001", "--format", "json"], served["root"]).out
    assert text(served["shown"]) == shown


def test_add_bug_with_steps_and_a_test_is_a_tool_error(served: dict[str, Any]) -> None:
    assert served["both"].get("result", {}).get("isError") is True


def test_add_bug_with_steps_and_a_test_holds_the_last_line_of_the_command(
    served: dict[str, Any], capsys: pytest.CaptureFixture[str]
) -> None:
    both = [*REFUSED_ARGV, "--steps", "fgraph init", "--test", TEST, "--seen-on", "0.58.0"]
    fgraph(both, served["root"])
    assert text(served["both"]) == capsys.readouterr().err.splitlines()[-1]


def test_add_bug_with_neither_steps_nor_a_test_is_a_tool_error(served: dict[str, Any]) -> None:
    assert served["neither"].get("result", {}).get("isError") is True


def test_add_bug_with_neither_holds_the_last_line_of_the_command(
    served: dict[str, Any], capsys: pytest.CaptureFixture[str]
) -> None:
    neither = [*REFUSED_ARGV, "--seen-on", "0.58.0"]
    fgraph(neither, served["root"])
    assert text(served["neither"]) == capsys.readouterr().err.splitlines()[-1]
