"""The criterion of S-0206: a session on fgraph mcp adds a guard Task through the tool add_task.

Run end to end as a real process, `fgraph mcp`, on a git repository with the development on and
one Story, S-0001. The Tasks the session adds are read back by fgraph show S-0001 --format json.
The identity of every commit comes from the environment and no git config is read. The tests that
need the tool to take guard are marked xfail, strict, until it does.
"""

import json
import os
import subprocess
import sys
from pathlib import Path
from typing import Any

import pytest

pytestmark = pytest.mark.functional

IDENTITY = {
    "GIT_AUTHOR_NAME": "a-name",
    "GIT_AUTHOR_EMAIL": "a-name@example.invalid",
    "GIT_COMMITTER_NAME": "a-name",
    "GIT_COMMITTER_EMAIL": "a-name@example.invalid",
}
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
REASON = "S-0206: add_task takes no guard"
xfail_until_guard = pytest.mark.xfail(strict=True, reason=REASON)


def git(cwd: Path, environ: dict[str, str], *args: str) -> None:
    """Run git in cwd with that environment; fails the test on a non-zero exit."""
    subprocess.run(["git", *args], cwd=cwd, env=environ, check=True, capture_output=True)


def fgraph(record: Path, environ: dict[str, str], *argv: str) -> subprocess.CompletedProcess[str]:
    """Run fgraph as a process in the record, with that environment."""
    return subprocess.run(
        [sys.executable, "-m", "flowgraph.cli", *argv],
        cwd=record,
        env=environ,
        capture_output=True,
        text=True,
        timeout=60,
    )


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
    """A repository on main with the development on and S-0001; the session and the listing."""
    path = tmp_path_factory.mktemp("record")
    empty = path.parent / "gitconfig-guard"
    empty.write_text("")
    environ = {
        **os.environ,
        **IDENTITY,
        "GIT_CONFIG_GLOBAL": str(empty),
        "GIT_CONFIG_NOSYSTEM": "1",
    }
    git(path, environ, "init", "--quiet", "--initial-branch", "main")
    (path / ".fgraph").mkdir()
    (path / ".fgraph" / "config.toml").write_text("[development]\nenabled = true\n", "utf-8")
    git(path, environ, "add", ".fgraph/config.toml")
    git(path, environ, "commit", "--quiet", "--message", "chore: turn the development on")
    assert fgraph(path, environ, *ADD_STORY).returncode == 0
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
    session = subprocess.run(
        [sys.executable, "-m", "flowgraph.cli", "mcp"],
        cwd=path,
        env=environ,
        input=messages,
        capture_output=True,
        text=True,
        timeout=120,
    )
    shown = fgraph(path, environ, *SHOW)
    return {"session": session.stdout, "shown": shown.stdout}


def replies(output: str) -> dict[Any, dict[str, Any]]:
    """The replies of the server by the id they answer."""
    parsed = [json.loads(line) for line in output.splitlines() if line.strip()]
    return {message.get("id"): message for message in parsed}


def guards(record: dict[str, Any]) -> dict[str, object]:
    """The guard of each Task of S-0001 by its title, as fgraph show --format json lists them."""
    item = json.loads(record["shown"])
    return {task["title"]: task.get("guard") for task in item.get("tasks", [])}


@xfail_until_guard
def test_the_guard_task_is_not_refused(record: dict[str, Any]) -> None:
    assert replies(record["session"]).get(1, {}).get("result", {}).get("isError") is not True


@xfail_until_guard
def test_the_guard_task_is_listed_with_guard_true(record: dict[str, Any]) -> None:
    assert guards(record).get(GUARDED) is True


def test_the_task_added_without_guard_is_listed_with_guard_false(record: dict[str, Any]) -> None:
    assert guards(record).get(PLAIN) is False
