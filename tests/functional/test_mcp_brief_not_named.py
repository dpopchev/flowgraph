"""The criterion of S-0236: the tool brief takes not_named and lists the files a Task does not name.

Run end to end in process, `fgraph mcp`, on a record in the fake git of
tests/functional/fake_git.py, where a started Task of S-0001 names src/named.py and another file is
changed.
"""

import json
from collections.abc import Sequence
from pathlib import Path
from typing import Any

import pytest

from flowgraph.cli import read_config
from tests.functional.command import fgraph_on_fake, mcp_session
from tests.functional.fake_git import FakeGit

pytestmark = pytest.mark.functional

CRITERION = ("--given", "a state", "--when", "an action", "--then", "another")
STORY_TITLE = "Raise the Stories fgraph lists from 0 to 1"
WORKTREE = Path("project.worktrees") / "S-0001-raise-the-stories-fgraph"
ON = "[development]\nenabled = true\n"


def started_task(tmp_path: Path, *, start_task: bool = True) -> tuple[FakeGit, Path]:
    """The fake repository and the worktree of a started Story whose T-0001 names src/named.py, or
    its checkout with a Story left in the Backlog when start_task is false: no worktree and no
    started Task.
    """
    repo = FakeGit(tmp_path / "project")
    checkout = repo.checkout
    record = checkout / ".fgraph"
    record.mkdir(parents=True)
    (record / "config.toml").write_text(ON, encoding="utf-8")
    repo.commit_all(checkout, "chore: turn the development on")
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
        fgraph_on_fake(argv, checkout, repo)
    if not start_task:
        return repo, checkout
    fgraph_on_fake(["start", "S-0001"], checkout, repo)
    worktree = tmp_path / WORKTREE
    fgraph_on_fake(["start", "T-0001"], worktree, repo)
    return repo, worktree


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


def session(
    repo: FakeGit, directory: Path, *arguments: dict[str, object]
) -> dict[Any, dict[str, Any]]:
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
    done = mcp_session(
        "".join(json.dumps(message) + "\n" for message in sent),
        directory,
        open_git=repo.open_git,
        load_config=read_config,
    )
    replies: dict[Any, dict[str, Any]] = {}
    for line in done.out.splitlines():
        message = json.loads(line)
        replies[message.get("id")] = message
    return replies


@pytest.fixture
def started(tmp_path: Path) -> tuple[FakeGit, Path]:
    """The fake repository and the worktree of a started Task, where src/named.py and other.txt
    are changed."""
    repo, worktree = started_task(tmp_path)
    changed(worktree, "src/named.py", "other.txt")
    return repo, worktree


def text_of(reply: dict[str, Any]) -> str:
    """The one text a tool call answered with."""
    return reply["result"]["content"][0]["text"]


def test_with_not_named_the_answer_lists_the_file_the_task_does_not_name(
    started: tuple[FakeGit, Path],
) -> None:
    repo, worktree = started
    reply = session(repo, worktree, {"id": "S-0001", "not_named": True})[1]
    assert json.loads(text_of(reply)) == ["other.txt"]


def test_with_not_named_the_call_is_no_error(started: tuple[FakeGit, Path]) -> None:
    repo, worktree = started
    reply = session(repo, worktree, {"id": "S-0001", "not_named": True})[1]
    assert reply["result"].get("isError", False) is False


def test_with_not_named_the_answer_is_the_text_the_command_prints(
    started: tuple[FakeGit, Path],
) -> None:
    repo, worktree = started
    reply = session(repo, worktree, {"id": "S-0001", "not_named": True})[1]
    printed = fgraph_on_fake(
        ["brief", "S-0001", "--format", "json", "--not-named"], worktree, repo
    ).out
    assert text_of(reply) == printed


def test_without_not_named_the_answer_is_the_whole_brief(started: tuple[FakeGit, Path]) -> None:
    repo, worktree = started
    reply = session(repo, worktree, {"id": "S-0001"})[1]
    printed = fgraph_on_fake(["brief", "S-0001", "--format", "json"], worktree, repo).out
    assert text_of(reply) == printed


def test_with_not_named_and_no_started_task_the_call_is_a_tool_error(tmp_path: Path) -> None:
    repo, checkout = started_task(tmp_path, start_task=False)
    reply = session(repo, checkout, {"id": "S-0001", "not_named": True})[1]
    assert reply["result"].get("isError") is True
