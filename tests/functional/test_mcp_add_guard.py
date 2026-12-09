"""The criterion of S-0206: a session on fgraph mcp adds a guard Task through the tool add_task.

Run end to end in process, `fgraph mcp`, on the fake git of tests/functional/fake_git.py with the
development on and one Story, S-0001. The Tasks the session adds are read back by fgraph show
S-0001 --format json. The tests of the tool taking guard run with no mark.
"""

import json
from typing import Any

import pytest

from flowgraph.cli import read_config
from tests.functional.command import fgraph_on_fake, mcp_session
from tests.functional.fake_git import FakeGit

pytestmark = pytest.mark.functional

ADD_STORY = (
    "add",
    "story",
    "a story",
    "--given",
    "a state",
    "--when",
    "an action",
    "--then",
    "another",
)
SHOW = ("show", "S-0001", "--format", "json")
GUARDED = "a guarded task"
PLAIN = "a plain task"


def call(id_: int, name: str, arguments: dict[str, object]) -> dict[str, object]:
    """A tools/call message of the id, with the arguments given."""
    return {
        "jsonrpc": "2.0",
        "id": id_,
        "method": "tools/call",
        "params": {"name": name, "arguments": arguments},
    }


def task_arguments(directory: str, title: str, **extra: object) -> dict[str, object]:
    """The arguments of add_task for a Task of S-0001 with that title, and the extra ones."""
    return {
        "directory": directory,
        "title": title,
        "parent": "S-0001",
        "output": "changed: gate.py",
        "check": "true",
        **extra,
    }


@pytest.fixture(scope="module")
def record(tmp_path_factory: pytest.TempPathFactory) -> dict[str, Any]:
    """A fake repository with the development on and S-0001; the session and the listing."""
    repo = FakeGit(tmp_path_factory.mktemp("record") / "project")
    path = repo.checkout
    (path / ".fgraph").mkdir()
    (path / ".fgraph" / "config.toml").write_text("[development]\nenabled = true\n", "utf-8")
    repo.commit_all(path, "chore: turn the development on")
    assert fgraph_on_fake(ADD_STORY, path, repo).status == 0
    directory = str(path)
    sent = (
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
        call(1, "add_task", task_arguments(directory, GUARDED, guard=True)),
        call(2, "add_task", task_arguments(directory, PLAIN)),
    )
    messages = "".join(json.dumps(message) + "\n" for message in sent)
    session = mcp_session(messages, path, open_git=repo.open_git, load_config=read_config)
    shown = fgraph_on_fake(SHOW, path, repo)
    return {"session": session.out, "shown": shown.out}


def replies(output: str) -> dict[Any, dict[str, Any]]:
    """The replies of the server by the id they answer."""
    parsed = [json.loads(line) for line in output.splitlines() if line.strip()]
    return {message.get("id"): message for message in parsed}


def guards(record: dict[str, Any]) -> dict[str, object]:
    """The guard of each Task of S-0001 by its title, as fgraph show --format json lists them."""
    item = json.loads(record["shown"])
    return {task["title"]: task.get("guard") for task in item.get("tasks", [])}


def test_the_guard_task_is_not_refused(record: dict[str, Any]) -> None:
    assert replies(record["session"]).get(1, {}).get("result", {}).get("isError") is not True


def test_the_guard_task_is_listed_with_guard_true(record: dict[str, Any]) -> None:
    assert guards(record).get(GUARDED) is True


def test_the_task_added_without_guard_is_listed_with_guard_false(record: dict[str, Any]) -> None:
    assert guards(record).get(PLAIN) is False
