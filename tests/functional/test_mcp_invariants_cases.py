"""The guard of S-0258: add_story, add_upkeep and amend of fgraph mcp take invariants and cases.

Served in process, `fgraph mcp`, on a record in a temporary directory: each call of a tool
answers as the command of the same name answers on that record, and a Then beside invariants is
refused with the command's last line.
"""

import json
from typing import Any

import pytest

from tests.functional.command import Session, fgraph

pytestmark = pytest.mark.functional

INVARIANTS = ["one invariant", "another invariant"]
AMENDED = ["amended invariant", "second amended invariant"]
CASES = ["a=>b", "c=>d"]
STATE = {"given": "a state", "when": "an action"}
REFUSED_ARGV = [
    "add",
    "story",
    "a refused story",
    "--given",
    "a state",
    "--when",
    "an action",
    "--then",
    "a state",
    "--invariant",
    "one invariant",
    "--invariant",
    "another invariant",
]


def text(reply: dict[str, Any]) -> str:
    """The text of the first content of the result of the reply; empty when there is none."""
    content = reply.get("result", {}).get("content") or [{}]
    return content[0].get("text", "")


def call(session: Session, name: str, **arguments: Any) -> dict[str, Any]:
    """The reply to a call of the tool with those arguments, the list ones included."""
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
    step["added_story"] = call(
        session, "add_story", directory=tree, title="a story title", invariant=INVARIANTS, **STATE
    )
    step["shown_story"] = call(session, "show", directory=tree, id="S-0001")
    step["added_upkeep"] = call(
        session, "add_upkeep", directory=tree, title="an upkeep title", case=CASES, **STATE
    )
    step["shown_upkeep"] = call(session, "show", directory=tree, id="U-0001")
    step["added_second"] = call(
        session, "add_story", directory=tree, title="a second story", then="a state", **STATE
    )
    step["amended"] = call(session, "amend", directory=tree, id="S-0002", invariant=AMENDED)
    step["shown_second"] = call(session, "show", directory=tree, id="S-0002")
    step["refused"] = call(
        session,
        "add_story",
        directory=tree,
        title="a refused story",
        then="a state",
        invariant=INVARIANTS,
        **STATE,
    )
    session.close()
    return step


def test_add_story_with_invariants_answers_as_the_command(served: dict[str, Any]) -> None:
    assert text(served["added_story"]) == "added S-0001\n"


def test_show_of_a_story_with_invariants_answers_as_the_command(served: dict[str, Any]) -> None:
    shown = fgraph(["show", "S-0001", "--format", "json"], served["root"]).out
    assert text(served["shown_story"]) == shown


def test_show_of_a_story_lists_its_invariants(served: dict[str, Any]) -> None:
    assert '"one invariant"' in text(served["shown_story"])


def test_add_upkeep_with_cases_answers_as_the_command(served: dict[str, Any]) -> None:
    assert text(served["added_upkeep"]) == "added U-0001\n"


def test_show_of_an_upkeep_with_cases_answers_as_the_command(served: dict[str, Any]) -> None:
    shown = fgraph(["show", "U-0001", "--format", "json"], served["root"]).out
    assert text(served["shown_upkeep"]) == shown


def test_show_of_an_upkeep_lists_its_cases(served: dict[str, Any]) -> None:
    assert len(json.loads(text(served["shown_upkeep"]))["criterion"]["cases"]) == len(CASES)


def test_amend_of_a_story_in_backlog_with_invariants_answers_as_the_command(
    served: dict[str, Any],
) -> None:
    assert text(served["amended"]) == "amended S-0002\n"


def test_show_after_amend_holds_the_amended_invariants(served: dict[str, Any]) -> None:
    shown = fgraph(["show", "S-0002", "--format", "json"], served["root"]).out
    assert text(served["shown_second"]) == shown


def test_a_then_beside_invariants_is_a_tool_error(served: dict[str, Any]) -> None:
    assert served["refused"].get("result", {}).get("isError") is True


def test_a_then_beside_invariants_holds_the_last_line_of_the_command(
    served: dict[str, Any], capsys: pytest.CaptureFixture[str]
) -> None:
    fgraph(REFUSED_ARGV, served["root"])
    last = capsys.readouterr().err.splitlines()[-1]
    assert text(served["refused"]) == last
