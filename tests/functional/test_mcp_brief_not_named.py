"""The criterion of S-0236: the tool brief takes not_named and lists the files a Task does not name.

Run end to end as a real process, `fgraph mcp`, on a record in a real git repository in a
temporary directory, where a started Task of S-0001 names src/named.py and another file is
changed; the identity of its commits comes from the environment and no git config is read.
"""

import json
import os
import subprocess
import sys
from collections.abc import Sequence
from pathlib import Path
from typing import Any

import pytest

from tests.functional.command import fgraph_on_git as fgraph

pytestmark = pytest.mark.functional

CRITERION = ("--given", "a state", "--when", "an action", "--then", "another")
STORY_TITLE = "Raise the Stories fgraph lists from 0 to 1"
WORKTREE = Path("project.worktrees") / "S-0001-raise-the-stories-fgraph"
ON = "[development]\nenabled = true\n"
IDENTITY = {
    "GIT_AUTHOR_NAME": "a developer",
    "GIT_AUTHOR_EMAIL": "developer@example.com",
    "GIT_COMMITTER_NAME": "a developer",
    "GIT_COMMITTER_EMAIL": "developer@example.com",
}


def git(cwd: Path, *args: str) -> str:
    """The output of the git command run in cwd, stripped; fails the test on a non-zero exit."""
    done = subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True, text=True)
    return done.stdout.strip()


def started_task(tmp_path: Path, *, start_task: bool = True) -> Path:
    """The worktree of a started Story whose T-0001 names src/named.py, or the checkout of a Story
    left in the Backlog when start_task is false: no worktree and no started Task.
    """
    checkout = tmp_path / "project"
    record = checkout / ".fgraph"
    record.mkdir(parents=True)
    git(checkout, "init", "--quiet", "--initial-branch", "main")
    (record / "config.toml").write_text(ON, encoding="utf-8")
    git(checkout, "add", ".fgraph/config.toml")
    git(checkout, "commit", "--quiet", "--message", "chore: turn the development on")
    add_task = [
        "add",
        "task",
        "a title",
        "--parent",
        "S-0001",
        "--output",
        "changed: src/named.py",
        "--check",
        "true",
    ]
    for argv in (["add", "story", STORY_TITLE, *CRITERION], add_task):
        fgraph(argv, checkout)
    if not start_task:
        return checkout
    fgraph(["start", "S-0001"], checkout)
    worktree = tmp_path / WORKTREE
    fgraph(["start", "T-0001"], worktree)
    return worktree


def changed(where: Path, *names: str) -> None:
    """Write each file with a change and a newline, its parents made; commit nothing."""
    for name in names:
        (where / name).parent.mkdir(parents=True, exist_ok=True)
        (where / name).write_text("a change\n", encoding="utf-8")


def call(id_: int, arguments: dict[str, object]) -> dict[str, object]:
    """A tools/call message of the tool brief, with the arguments given."""
    return {
        "jsonrpc": "2.0",
        "id": id_,
        "method": "tools/call",
        "params": {"name": "brief", "arguments": arguments},
    }


def session(directory: Path, *arguments: dict[str, object]) -> dict[Any, dict[str, Any]]:
    """The replies of a session that calls brief once per arguments given, each id from 1."""
    sent: Sequence[dict[str, Any]] = (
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
        *(
            call(id_, {"directory": str(directory), **each})
            for id_, each in enumerate(arguments, 1)
        ),
    )
    done = subprocess.run(
        [sys.executable, "-m", "flowgraph.cli", "mcp"],
        cwd=directory,
        env={**os.environ, **IDENTITY},
        input="".join(json.dumps(message) + "\n" for message in sent),
        capture_output=True,
        text=True,
        timeout=60,
    )
    replies: dict[Any, dict[str, Any]] = {}
    for line in done.stdout.splitlines():
        message = json.loads(line)
        replies[message.get("id")] = message
    return replies


@pytest.fixture(autouse=True)
def environment(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """The identity of every commit from the environment, and no git config of the machine."""
    for name, value in IDENTITY.items():
        monkeypatch.setenv(name, value)
    empty = tmp_path / "gitconfig"
    empty.touch()
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", str(empty))
    monkeypatch.setenv("GIT_CONFIG_NOSYSTEM", "1")


@pytest.fixture
def worktree(tmp_path: Path) -> Path:
    """The worktree of a started Task, where src/named.py and other.txt are changed."""
    worktree = started_task(tmp_path)
    changed(worktree, "src/named.py", "other.txt")
    return worktree


def text_of(reply: dict[str, Any]) -> str:
    """The one text a tool call answered with."""
    return reply["result"]["content"][0]["text"]


def test_with_not_named_the_answer_lists_the_file_the_task_does_not_name(worktree: Path) -> None:
    reply = session(worktree, {"id": "S-0001", "not_named": True})[1]
    assert json.loads(text_of(reply)) == ["other.txt"]


def test_with_not_named_the_call_is_no_error(worktree: Path) -> None:
    reply = session(worktree, {"id": "S-0001", "not_named": True})[1]
    assert reply["result"].get("isError", False) is False


def test_with_not_named_the_answer_is_the_text_the_command_prints(worktree: Path) -> None:
    reply = session(worktree, {"id": "S-0001", "not_named": True})[1]
    printed = fgraph(["brief", "S-0001", "--format", "json", "--not-named"], worktree).out
    assert text_of(reply) == printed


def test_without_not_named_the_answer_is_the_whole_brief(worktree: Path) -> None:
    reply = session(worktree, {"id": "S-0001"})[1]
    printed = fgraph(["brief", "S-0001", "--format", "json"], worktree).out
    assert text_of(reply) == printed


def test_with_not_named_and_no_started_task_the_call_is_a_tool_error(tmp_path: Path) -> None:
    checkout = started_task(tmp_path, start_task=False)
    reply = session(checkout, {"id": "S-0001", "not_named": True})[1]
    assert reply["result"].get("isError") is True
