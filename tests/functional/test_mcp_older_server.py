"""The criterion of B-0118: a running mcp older than the installed fgraph says so in every answer.

Run in process through `mcp_session`, the version installed now 99.0.0, so the server running is
the older one; each tool answer holds a text that asks to reconnect the session.
"""

import json
from pathlib import Path
from typing import Any

import pytest

from tests.functional.command import fgraph, mcp_session

pytestmark = pytest.mark.functional

NEWER = "99.0.0"
ADD_STORY = [
    *("add", "story", "Cut the answers of an old server"),
    *("--given", "a state", "--when", "an action", "--then", "another"),
]


@pytest.fixture
def record(tmp_path: Path) -> Path:
    assert fgraph(ADD_STORY, tmp_path).status == 0
    return tmp_path


def called(directory: Path, name: str, installed: str | None, **arguments: Any) -> dict[str, Any]:
    """The reply to the one call of the tool, the version installed now being `installed`."""
    message = {
        "jsonrpc": "2.0",
        "id": 1,
        "method": "tools/call",
        "params": {"name": name, "arguments": {"directory": str(directory), **arguments}},
    }
    outcome = mcp_session(json.dumps(message) + "\n", directory, installed=installed)
    reply: dict[str, Any] = json.loads(outcome.out)
    return reply


def said(reply: dict[str, Any]) -> list[str]:
    """The texts of a reply: those of its result, or the message of its error."""
    if "error" in reply:
        return [reply["error"]["message"]]
    return [each["text"] for each in reply["result"]["content"]]


def test_status_with_a_newer_install_ends_with_a_text_naming_it_to_reconnect(record: Path) -> None:
    texts = said(called(record, "status", NEWER))
    assert ("reconnect" in texts[-1], NEWER in texts[-1], len(texts) > 1) == (True, True, True)


def test_the_output_of_status_stays_the_first_text(record: Path) -> None:
    assert "reconnect" not in said(called(record, "status", NEWER))[0]


def test_the_same_version_gives_no_text_to_reconnect(record: Path) -> None:
    assert "reconnect" not in "".join(said(called(record, "status", None)))


def test_an_argument_refusal_says_reconnect(record: Path) -> None:
    assert "reconnect" in said(called(record, "brief", NEWER, id="S-0001", unknown=1))[-1]


def test_a_run_refusal_says_reconnect(record: Path) -> None:
    assert "reconnect" in said(called(record, "start", NEWER, id="S-9999"))[-1]


def test_a_record_the_server_refuses_says_reconnect(record: Path) -> None:
    (record / ".fgraph" / "items" / "S-0001.toml").write_text("not = [valid toml", encoding="utf-8")
    assert "reconnect" in said(called(record, "status", NEWER))[-1]
