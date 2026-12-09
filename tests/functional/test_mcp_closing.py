"""The criterion of S-0160: an agent lands its work item and keeps the answer of its closing.

Run end to end in process, `fgraph mcp`, on the fake git of tests/functional/fake_git.py with the
development on, a gate and a started Story whose one Task is completed: the tools land and verify
are called on main and leave the Story as the commands leave it.
"""

import json
from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import pytest

from flowgraph.cli import read_config
from flowgraph.development.git_command import GitError
from tests.functional.command import Effects, Outcome, fgraph_on_fake, mcp_session
from tests.functional.fake_git import FakeGit

pytestmark = pytest.mark.functional

LEAF = "S-0001-raise-the-landings-of"
HELD = (
    "fgraph: error: S-0001 cannot land: development.approver = developer, the landing waits for "
    "the developer -- run fgraph land S-0001 --approved once the developer approves it"
)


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
        """The configuration read, every gate and check passing, and the fake git."""
        return {
            "open_git": self.repo.open_git,
            "load_config": read_config,
            "run_gate": lambda command, directory: 0,
            "run_check": lambda command, directory: 0,
        }


def cli(project: Project, *argv: str, cwd: Path | None = None) -> Outcome:
    """Run fgraph in the project, or in cwd, on its fake git."""
    return fgraph_on_fake(argv, cwd or project.path, project.repo, **project.effects)


def repository(base: Path, approver: str) -> Project:
    """A repository holding a started Story whose one Task is completed on its branch."""
    made = Project(FakeGit(base / "project"))
    path = made.path
    (path / ".fgraph").mkdir()
    config = f'[development]\nenabled = true\ngate = "echo gated"\napprover = "{approver}"\n'
    (path / ".fgraph" / "config.toml").write_text(config, "utf-8")
    made.repo.commit_all(path, "chore: turn the development on")
    story = ["add", "story", "Raise the landings of fgraph from 0 to 1"]
    story += ["--given", "a state", "--when", "an action", "--then", "another"]
    task = ["add", "task", "a task title", "--parent", "S-0001"]
    task += ["--output", "changed: work.txt", "--check", "test -f work.txt"]
    for argv in (story, task, ["start", "S-0001"]):
        assert cli(made, *argv).status == 0
    assert cli(made, "start", "T-0001", cwd=made.worktree).status == 0
    (made.worktree / "work.txt").write_text("the work of T-0001\n", "utf-8")
    sha = made.repo.commit_all(made.worktree, "feat: the work of T-0001")
    assert cli(made, "complete", "T-0001", "--commit", sha, cwd=made.worktree).status == 0
    return made


def messages(project: Path) -> str:
    """The messages an agent sends, one JSON a line: the handshake, the list, land and verify."""
    directory = str(project)
    calls = (
        ("land", {"directory": directory, "id": "S-0001", "message": "feat: land S-0001"}),
        (
            "verify",
            {"directory": directory, "id": "S-0001", "answer": "yes", "text": "it holds"},
        ),
    )
    sent: list[dict[str, Any]] = [
        {
            "jsonrpc": "2.0",
            "id": 0,
            "method": "initialize",
            "params": {"protocolVersion": "2025-11-25", "capabilities": {}},
        },
        {"jsonrpc": "2.0", "method": "notifications/initialized"},
        {"jsonrpc": "2.0", "id": 1, "method": "tools/list"},
    ]
    for number, (name, arguments) in enumerate(calls, start=2):
        params = {"name": name, "arguments": arguments}
        sent.append({"jsonrpc": "2.0", "id": number, "method": "tools/call", "params": params})
    return "".join(json.dumps(message) + "\n" for message in sent)


@dataclass(frozen=True)
class Run:
    """A repository and what its session of the server printed."""

    project: Project
    session: Outcome


def session_of(base: Path, approver: str) -> Run:
    """Build the repository and run the server on it, its input written whole and closed."""
    made = repository(base, approver)
    session = mcp_session(messages(made.path), made.path, **made.effects)
    return Run(made, session)


@pytest.fixture(scope="module")
def agent(tmp_path_factory: pytest.TempPathFactory) -> Run:
    """The repository whose approver is the agent, and its session."""
    return session_of(tmp_path_factory.mktemp("agent"), "agent")


@pytest.fixture(scope="module")
def developer(tmp_path_factory: pytest.TempPathFactory) -> Run:
    """The repository whose approver is the developer, and its session."""
    return session_of(tmp_path_factory.mktemp("developer"), "developer")


def parsed(line: str) -> dict[str, Any]:
    """The JSON object of the line, or an empty one when it is none."""
    try:
        message = json.loads(line)
    except json.JSONDecodeError:
        return {}
    return message if isinstance(message, dict) else {}


def replies(run: Run) -> dict[Any, dict[str, Any]]:
    """The replies of the server by the id they answer."""
    return {message.get("id"): message for message in map(parsed, run.session.out.splitlines())}


def result(run: Run, id_: Any) -> dict[str, Any]:
    """The result of the reply under that id, or an empty one."""
    return replies(run).get(id_, {}).get("result", {})


def text(run: Run, id_: Any) -> str:
    """The text of the first content of the result under that id; empty when there is none."""
    content = result(run, id_).get("content") or [{}]
    return content[0].get("text", "")


def items(node: Any) -> Iterator[dict[str, Any]]:
    """Each dict of the JSON tree that holds an id."""
    if isinstance(node, dict):
        if "id" in node:
            yield node
        for value in node.values():
            yield from items(value)
    elif isinstance(node, list):
        for value in node:
            yield from items(value)


def story(run: Run) -> dict[str, Any]:
    """S-0001 as fgraph status --format json prints it on main."""
    printed = json.loads(cli(run.project, "status", "--format", "json").out)
    return next(item for item in items(printed) if item["id"] == "S-0001" and "state" in item)


def rev(run: Run, name: str) -> str:
    """The sha of the commit the repository knows by that name; empty when it knows none."""
    try:
        return run.project.repo.at(name).sha
    except GitError:
        return ""


def test_the_land_answers_its_line(agent: Run) -> None:
    assert text(agent, 2).startswith("landed S-0001 at")


def test_the_verify_answers_its_line(agent: Run) -> None:
    assert text(agent, 3) == "verified S-0001\n"


def test_the_story_is_completed_on_main(agent: Run) -> None:
    assert story(agent)["state"] == "completed"


def test_the_story_is_completed_at_the_merge_commit(agent: Run) -> None:
    listed = agent.project.repo.subjects("main")
    merge = [sha for sha, message in listed if message == "feat: land S-0001"]
    assert [rev(agent, str(story(agent)["commit"]))] == merge


def test_the_answer_and_its_text_are_kept(agent: Run) -> None:
    shown = cli(agent.project, "show", "S-0001").out
    kept = [
        (words[1], words[4:])
        for words in (line.split() for line in shown.splitlines())
        if words[:1] == ["verified"]
    ]
    assert kept == [("yes", ["it", "holds"])]


def test_every_line_of_stdout_is_a_reply(agent: Run) -> None:
    assert [parsed(line).get("jsonrpc") for line in agent.session.out.splitlines()] == ["2.0"] * 4


def test_a_landing_waiting_for_the_developer_is_a_tool_error(developer: Run) -> None:
    assert result(developer, 2).get("isError") is True


def test_a_landing_waiting_for_the_developer_holds_its_one_line(developer: Run) -> None:
    assert result(developer, 2).get("content") == [{"type": "text", "text": HELD}]


def test_a_landing_waiting_for_the_developer_leaves_the_story_started(developer: Run) -> None:
    assert story(developer)["state"] == "started"


def test_no_tool_takes_the_approval_of_a_landing(agent: Run) -> None:
    tools = result(agent, 1).get("tools", [])
    assert [tool["name"] for tool in tools if "approved" in tool["inputSchema"]["properties"]] == []
