"""The criterion of S-0243: a coordinator brings the branch of a started work item up to main
through fgraph mcp.

Run end to end in process, `fgraph mcp`, on the fake git of tests/functional/fake_git.py with the
development on: a Story is started on main, so its worktree exists; main then gains a commit the
branch lacks; the tool sync is called in that worktree, then again, and once on the checkout of
main. Its reply is the line fgraph sync prints, or its one line of refusal as a tool error.
"""

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import pytest

from flowgraph.cli import read_config
from tests.functional.command import Effects, Outcome, fgraph_on_fake, mcp_session
from tests.functional.fake_git import FakeGit

pytestmark = pytest.mark.functional

ADD_STORY = [
    *("add", "story", "Raise the syncs of fgraph from 0 to 1"),
    *("--given", "a state", "--when", "an action", "--then", "another"),
]
ADD_TASK = [
    *("add", "task", "a task title", "--parent", "S-0001"),
    *("--output", "changed: work.txt", "--check", "test -f work.txt"),
]
LEAF = "S-0001-raise-the-syncs-of"
MERGED = f"merged main into wi/{LEAF} at "
REFUSAL = "fgraph: error: fgraph sync runs on the branch of a work item, wi/<id>-<slug>: "


@dataclass(frozen=True)
class Project:
    """A fake git repository holding a record, and what every run on it is given."""

    repo: FakeGit

    @property
    def path(self) -> Path:
        """The checkout of main."""
        return self.repo.checkout

    @property
    def worktree(self) -> Path:
        """The worktree of S-0001, beside the project."""
        return self.path.parent / f"{self.path.name}.worktrees" / LEAF

    @property
    def effects(self) -> Effects:
        """The configuration read, every check passing, and the fake git."""
        return {
            "open_git": self.repo.open_git,
            "load_config": read_config,
            "run_check": lambda command, directory: 0,
        }


def cli(project: Project, *argv: str) -> Outcome:
    """Run fgraph in the project, on its fake git."""
    return fgraph_on_fake(argv, project.path, project.repo, **project.effects)


@pytest.fixture(scope="module")
def project(tmp_path_factory: pytest.TempPathFactory) -> Project:
    """A repository whose first commit turns the development on, and a Story on it."""
    made = Project(FakeGit(tmp_path_factory.mktemp("project") / "project"))
    (made.path / ".fgraph").mkdir()
    (made.path / ".fgraph" / "config.toml").write_text("[development]\nenabled = true\n", "utf-8")
    made.repo.commit_all(made.path, "chore: turn the development on")
    for argv in (ADD_STORY, ADD_TASK):
        assert cli(made, *argv).status == 0
    return made


def parsed(line: str) -> dict[str, Any]:
    """The JSON object of the line, or an empty one when it is none."""
    try:
        message = json.loads(line)
    except json.JSONDecodeError:
        return {}
    return message if isinstance(message, dict) else {}


class Session:
    """fgraph mcp served in process on the repository: each request one line given, one read."""

    def __init__(self, project: Project) -> None:
        self.project = project
        self.lines: list[str] = []
        self.requests = 0

    def served(self, message: dict[str, Any]) -> str:
        """The lines the server writes to the one line of the message; empty for a notification."""
        return mcp_session(
            json.dumps(message) + "\n", self.project.path, **self.project.effects
        ).out

    def send(self, message: dict[str, Any]) -> bool:
        """Give the server the message as one line; its reply, if any, is kept."""
        self.lines += self.served(message).splitlines(keepends=True)
        return True

    def request(self, method: str, params: dict[str, Any]) -> dict[str, Any]:
        """Give the server a request with the next id; the reply read, or an empty one."""
        message = {"jsonrpc": "2.0", "id": self.requests, "method": method, "params": params}
        self.requests += 1
        read = self.served(message)
        if read:
            self.lines.append(read)
        return parsed(read)

    def call(self, name: str, **arguments: str) -> dict[str, Any]:
        """The reply to a call of the tool with those arguments."""
        return self.request("tools/call", {"name": name, "arguments": arguments})

    def close(self) -> Outcome:
        """End the input of the server: its exit status."""
        return mcp_session("", self.project.path, **self.project.effects)


def text(reply: dict[str, Any]) -> str:
    """The text of the first content of the result of the reply; empty when there is none."""
    content = reply.get("result", {}).get("content") or [{}]
    return content[0].get("text", "")


@pytest.fixture(scope="module")
def syncs(project: Project) -> dict[str, Any]:
    """Each step of the session by its name: a reply, a sha or a list, in the order run."""
    session = Session(project)
    tree = str(project.worktree)
    step: dict[str, Any] = {}
    session.request("initialize", {"protocolVersion": "2025-11-25", "capabilities": {}})
    session.send({"jsonrpc": "2.0", "method": "notifications/initialized"})
    session.call("start", directory=str(project.path), id="S-0001", agent="sonnet-a1")
    (project.path / "main.txt").write_text("a change on main\n", encoding="utf-8")
    project.repo.commit_all(project.path, "feat: a change on main", "main.txt")
    step["before"] = project.repo.head(project.worktree).sha
    step["merged"] = session.call("sync", directory=tree)
    step["after"] = project.repo.head(project.worktree).sha
    step["again"] = session.call("sync", directory=tree)
    step["on_main"] = session.call("sync", directory=str(project.path))
    tools = session.request("tools/list", {}).get("result", {}).get("tools", [])
    step["listed"] = [tool.get("name") for tool in tools]
    schema = next((tool for tool in tools if tool.get("name") == "sync"), {})
    step["required"] = sorted(schema.get("inputSchema", {}).get("required", []))
    step["properties"] = sorted(schema.get("inputSchema", {}).get("properties", {}))
    step["ended"] = session.close()
    return {**step, "lines": session.lines, "requests": session.requests}


def test_the_sync_merges_main_and_answers_its_line(syncs: dict[str, Any], project: Project) -> None:
    short = project.repo.short_sha(project.worktree, "HEAD")
    assert text(syncs["merged"]) == f"{MERGED}{short}\n"


def test_the_sync_moves_the_branch_to_a_merge_commit(syncs: dict[str, Any]) -> None:
    assert syncs["after"] != syncs["before"]


def test_a_sync_of_a_branch_holding_main_says_so(syncs: dict[str, Any], project: Project) -> None:
    short = project.repo.short_sha(project.worktree, "HEAD")
    assert text(syncs["again"]) == f"wi/{LEAF} holds main already at {short}\n"


def test_a_sync_on_the_checkout_of_main_is_a_tool_error(syncs: dict[str, Any]) -> None:
    assert syncs["on_main"].get("result", {}).get("isError") is True


def test_the_refused_sync_holds_its_one_line(syncs: dict[str, Any]) -> None:
    assert text(syncs["on_main"]).startswith(REFUSAL)
    assert text(syncs["on_main"]).endswith("is on main")


def test_the_sync_is_listed(syncs: dict[str, Any]) -> None:
    assert "sync" in syncs["listed"]


def test_the_sync_requires_the_directory_alone(syncs: dict[str, Any]) -> None:
    assert syncs["required"] == ["directory"]
    assert syncs["properties"] == ["directory"]


def test_every_line_of_stdout_is_a_reply(syncs: dict[str, Any]) -> None:
    assert [parsed(line).get("jsonrpc") for line in syncs["lines"]] == ["2.0"] * syncs["requests"]


def test_the_server_exits_with_zero_when_its_input_closes(syncs: dict[str, Any]) -> None:
    assert syncs["ended"].status == 0
