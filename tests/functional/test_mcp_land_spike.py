"""The criterion of S-0269: an agent lands a Spike with its decision and answer by the tool land.

Run end to end in process, `fgraph mcp`, on the fake git of tests/functional/fake_git.py with the
development on, a gate and a started Spike whose one Task is completed: the tool land is called on
main with a message, a decision and an answer, and the Spike is left completed with them kept.
"""

import json
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest

from flowgraph.cli import read_config
from tests.functional.command import Effects, Outcome, fgraph_on_fake, mcp_session
from tests.functional.fake_git import FakeGit

pytestmark = pytest.mark.functional

LEAF = "Q-0001-does-the-landing-keep"
DECISION = "no index is built"


def effects(repo: FakeGit) -> Effects:
    """The configuration read, every gate and check passing, and the fake git."""
    return {
        "open_git": repo.open_git,
        "load_config": read_config,
        "run_gate": lambda command, directory: 0,
        "run_check": lambda command, directory: 0,
    }


def cli(repo: FakeGit, *argv: str, cwd: Path) -> Outcome:
    """Run fgraph in cwd on the fake git of the repository."""
    return fgraph_on_fake(argv, cwd, repo, **effects(repo))


def repository(base: Path) -> tuple[FakeGit, Path]:
    """A repository with a started Spike whose one Task is completed; its checkout and worktree."""
    repo = FakeGit(base / "project")
    path = repo.checkout
    (path / ".fgraph").mkdir()
    config = '[development]\nenabled = true\ngate = "echo gated"\napprover = "agent"\n'
    (path / ".fgraph" / "config.toml").write_text(config, "utf-8")
    repo.commit_all(path, "chore: turn the development on")
    spike = ["add", "spike", "Does the landing keep a decision?"]
    spike += ["--hypothesis", "Is the decision of a Spike kept by its landing?"]
    spike += ["--description", "falsified by: x\nbudget: one run"]
    task = ["add", "task", "a task title", "--parent", "Q-0001"]
    task += ["--output", "changed: work.txt", "--check", "test -f work.txt"]
    worktree = path.parent / f"{path.name}.worktrees" / LEAF
    for argv in (spike, task, ["start", "Q-0001"]):
        assert cli(repo, *argv, cwd=path).status == 0
    assert cli(repo, "start", "T-0001", cwd=worktree).status == 0
    (worktree / "work.txt").write_text("the work of T-0001\n", "utf-8")
    sha = repo.commit_all(worktree, "feat: the work of T-0001")
    assert cli(repo, "complete", "T-0001", "--commit", sha, cwd=worktree).status == 0
    return repo, path


def messages(path: Path) -> str:
    """The messages an agent sends: the handshake, the list and one land with its decision."""
    land = {
        "directory": str(path),
        "id": "Q-0001",
        "message": "feat: land Q-0001",
        "decision": DECISION,
        "answer": "no",
    }
    sent: list[dict[str, Any]] = [
        {
            "jsonrpc": "2.0",
            "id": 0,
            "method": "initialize",
            "params": {"protocolVersion": "2025-11-25", "capabilities": {}},
        },
        {"jsonrpc": "2.0", "method": "notifications/initialized"},
        {"jsonrpc": "2.0", "id": 1, "method": "tools/list"},
        {
            "jsonrpc": "2.0",
            "id": 2,
            "method": "tools/call",
            "params": {"name": "land", "arguments": land},
        },
    ]
    return "".join(json.dumps(message) + "\n" for message in sent)


def session(base: Path) -> tuple[FakeGit, Path, str]:
    """The repository, its checkout, and what the server printed for the session."""
    repo, path = repository(base)
    out = mcp_session(messages(path), path, **effects(repo)).out
    return repo, path, out


@pytest.fixture(scope="module")
def landed(tmp_path_factory: pytest.TempPathFactory) -> tuple[FakeGit, Path, str]:
    """The repository of the Spike, and what the session of the server printed for its land."""
    return session(tmp_path_factory.mktemp("spike"))


def nodes(node: Any) -> Iterator[dict[str, Any]]:
    """Each dict of the JSON tree, the tree itself included."""
    if isinstance(node, dict):
        yield node
        for value in node.values():
            yield from nodes(value)
    elif isinstance(node, list):
        for value in node:
            yield from nodes(value)


def reply_of(out: str, id_: int) -> dict[str, Any]:
    """The reply the server printed under that id, or an empty one."""
    for line in out.splitlines():
        message = json.loads(line)
        if message.get("id") == id_:
            return message
    return {}


def test_the_land_of_the_spike_answers_its_line(landed: tuple[FakeGit, Path, str]) -> None:
    text = reply_of(landed[2], 2)["result"]["content"][0]["text"]
    assert text.startswith("landed Q-0001 at")


def test_the_spike_is_completed_on_main(landed: tuple[FakeGit, Path, str]) -> None:
    repo, path, _ = landed
    printed = json.loads(cli(repo, "status", "--format", "json", cwd=path).out)
    states = [item["state"] for item in nodes(printed) if item.get("id") == "Q-0001"]
    assert states == ["completed"]


def test_the_decision_and_its_answer_are_kept(landed: tuple[FakeGit, Path, str]) -> None:
    repo, path, _ = landed
    shown = cli(repo, "show", "Q-0001#1", cwd=path).out
    assert f"{DECISION} (answer no)" in shown


def test_the_tool_land_takes_the_decision_and_the_answer(
    landed: tuple[FakeGit, Path, str],
) -> None:
    tools = reply_of(landed[2], 1)["result"]["tools"]
    land = next(tool for tool in tools if tool["name"] == "land")
    assert "decision" in land["inputSchema"]["properties"]
