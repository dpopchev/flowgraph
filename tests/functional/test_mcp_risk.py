"""The criterion of S-0323: the tools of fgraph mcp add a Risk, complete it and land it.

Run end to end in process, `fgraph mcp`, on the fake git of tests/functional/fake_git.py with the
development on: a started Risk whose one Task is completed, a Risk to complete with no Task and a
Risk that waits for nothing. One session calls add_risk, then complete and land with the answer and
the decision of a Risk. Each test failed on main until add_risk was a tool, and carried a
strict expected-failure mark with the reason S-0323 till then.
"""

import json
from pathlib import Path
from typing import Any

import pytest

from flowgraph.cli import read_config
from tests.functional.command import Effects, mcp_session
from tests.functional.fake_git import FakeGit
from tests.functional.risk_setup import STORY, begin, fgraph, finish, plan
from tests.mcp.tools.test_listed_size import CEILING

pytestmark = pytest.mark.functional

SPIKE_RISK = ["add", "risk", "The disk fills", "--trigger", "a full write", "--impact", "lost"]
WAITING = ["add", "risk", "The queue stalls", "--trigger", "a stuck job", "--impact", "late"]
ADDED = {
    "title": "The cache is read stale",
    "trigger": "a read returns an old value",
    "impact": "a wrong answer is shown",
    "response": "key the cache by its version",
    "complexity": "low",
    "about": [],
}
CALLS = {
    2: ("add_risk", ADDED),
    3: ("add_risk", {**ADDED, "depends_on": ["S-9999"]}),
    4: ("add_risk", {"title": "No trigger", "impact": "late"}),
    5: ("complete", {"id": "R-0002", "answer": "resolved", "decision": "the disk is mirrored"}),
    6: ("complete", {"id": "R-0003", "answer": "mitigated", "decision": "the queue is bounded"}),
    7: ("land", {"id": "R-0001", "answer": "mitigated", "decision": "keyed", "message": "feat: x"}),
    8: ("amend", {"id": "R-0004", "trigger": "a late read"}),
    9: ("amend", {"id": "R-0004", "impact": "a late answer"}),
    10: ("amend", {"id": "R-0004", "response": "expire the cache"}),
    11: ("amend", {"id": "S-0001", "trigger": "a late read"}),
}


def effects(repo: FakeGit) -> Effects:
    """The configuration read, every gate and check passing, and the fake git."""
    return {
        "open_git": repo.open_git,
        "load_config": read_config,
        "run_gate": lambda command, directory: 0,
        "run_check": lambda command, directory: 0,
    }


def messages(path: Path) -> str:
    """The handshake, the list and the calls an agent makes, one a line, each in the directory."""
    sent: list[dict[str, Any]] = [
        {"jsonrpc": "2.0", "id": 0, "method": "initialize", "params": {}},
        {"jsonrpc": "2.0", "method": "notifications/initialized"},
        {"jsonrpc": "2.0", "id": 1, "method": "tools/list"},
    ]
    for id_, (name, arguments) in CALLS.items():
        params = {"name": name, "arguments": {"directory": str(path), **arguments}}
        sent.append({"jsonrpc": "2.0", "id": id_, "method": "tools/call", "params": params})
    return "".join(json.dumps(message) + "\n" for message in sent)


@pytest.fixture(scope="module")
def replies(tmp_path_factory: pytest.TempPathFactory) -> dict[int, dict[str, Any]]:
    """What the server answered, by request id, to the session on a record with three Risks."""
    repo = FakeGit(tmp_path_factory.mktemp("risk") / "project")
    path = finish(begin(plan(repo), repo), repo)
    for argv in (SPIKE_RISK, WAITING, STORY):
        assert fgraph(argv, path, repo).status == 0
    out = mcp_session(messages(path), path, **effects(repo)).out
    return {each["id"]: each for each in map(json.loads, out.splitlines())}


def text_of(reply: dict[str, Any]) -> str:
    """The first text of the result of a call, or the message of the error of the protocol."""
    if "error" in reply:
        return reply["error"]["message"]
    return reply["result"]["content"][0]["text"]


def test_add_risk_is_answered_as_its_command_prints(replies: dict[int, dict[str, Any]]) -> None:
    assert text_of(replies[2]) == "added R-0004\n"


def test_a_call_the_command_refuses_is_answered_as_an_error_with_its_text(
    replies: dict[int, dict[str, Any]],
) -> None:
    refused = replies[3]["result"]
    assert (refused["isError"], text_of(replies[3])) == (
        True,
        "fgraph: error: no Story S-9999 in the record",
    )


def test_a_call_that_lacks_the_trigger_is_refused_with_its_name(
    replies: dict[int, dict[str, Any]],
) -> None:
    assert text_of(replies[4]).startswith("the arguments of add_risk are refused: trigger")


def test_the_array_lists_add_risk_within_the_ceiling(replies: dict[int, dict[str, Any]]) -> None:
    tools = replies[1]["result"]["tools"]
    listed = json.dumps(tools, separators=(",", ":"))
    assert ("add_risk" in [tool["name"] for tool in tools], len(listed) <= CEILING) == (True, True)


def test_complete_answers_a_risk_with_its_answer_and_decision(
    replies: dict[int, dict[str, Any]],
) -> None:
    assert text_of(replies[5]) == "completed R-0002\n"


def test_complete_of_a_risk_the_command_refuses_is_an_error_with_its_text(
    replies: dict[int, dict[str, Any]],
) -> None:
    refused = replies[6]["result"]
    assert (refused["isError"], text_of(replies[6])) == (
        True,
        "fgraph: error: R-0003 is completed as mitigated once an item it depends on is "
        "completed: it depends on none, amend it with --depends-on ID",
    )


def test_land_answers_a_risk_with_its_answer_and_decision(
    replies: dict[int, dict[str, Any]],
) -> None:
    assert text_of(replies[7]).startswith("landed R-0001 at ")


@pytest.mark.parametrize("request_id", [8, 9, 10])
def test_amend_answers_each_part_of_a_risk_as_its_command_prints(
    replies: dict[int, dict[str, Any]], request_id: int
) -> None:
    assert text_of(replies[request_id]) == "amended R-0004\n"


def test_amend_of_a_part_of_a_risk_on_a_story_is_an_error_with_the_text_of_the_command(
    replies: dict[int, dict[str, Any]],
) -> None:
    refused = replies[11]["result"]
    assert (refused["isError"], text_of(replies[11])) == (
        True,
        "fgraph: error: S-0001 has no trigger, impact or response: it states a Given / When / Then",
    )
