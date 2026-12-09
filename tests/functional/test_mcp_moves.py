"""The criterion of S-0159: an agent moves its work item and its Tasks through fgraph mcp.

Run end to end in process, `fgraph mcp`, on the fake git of tests/functional/fake_git.py with the
development on: the start is called on main, the moves of a Task in the worktree of its Story, and
each is written there as the command line writes it.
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
    *("add", "story", "Raise the moves of fgraph from 0 to 1"),
    *("--given", "a state", "--when", "an action", "--then", "another"),
]
ADD_TASKS = (
    [
        *("add", "task", "a task title", "--parent", "S-0001"),
        *("--output", "changed: work.txt", "--check", "echo checked && test -f work.txt"),
    ],
    [
        *("add", "task", "another task title", "--parent", "S-0001"),
        *("--output", "changed: more.txt", "--check", "exit 3"),
    ],
)
LEAF = "S-0001-raise-the-moves-of"
MOVES = ["block", "complete", "hand", "note", "start", "unblock"]
ADD_SECOND = ["add", "story", "a second story", "--given", "a", "--when", "b", "--then", "c"]
REFUSAL = 'fgraph: error: T-0002 cannot complete: its check "exit 3" exited with status 3'


def check(command: str, directory: Path) -> int:
    """The check of a Task as its command says: `exit 3` exits with 3, every other passes."""
    return 3 if command == "exit 3" else 0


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
        """The configuration read, each check as its command says, and the fake git."""
        return {
            "open_git": self.repo.open_git,
            "load_config": read_config,
            "run_check": check,
        }


def cli(project: Project, *argv: str) -> Outcome:
    """Run fgraph in the project, on its fake git."""
    return fgraph_on_fake(argv, project.path, project.repo, **project.effects)


@pytest.fixture(scope="module")
def project(tmp_path_factory: pytest.TempPathFactory) -> Project:
    """A repository whose first commit turns the development on, a Story with two Tasks planned."""
    made = Project(FakeGit(tmp_path_factory.mktemp("project") / "project"))
    (made.path / ".fgraph").mkdir()
    (made.path / ".fgraph" / "config.toml").write_text("[development]\nenabled = true\n", "utf-8")
    made.repo.commit_all(made.path, "chore: turn the development on")
    for argv in (ADD_STORY, *ADD_TASKS):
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


def committed(project: Project, name: str, task: str) -> str:
    """Commit a file of that name in the worktree of S-0001; its sha, or no commit without one."""
    if not project.worktree.is_dir():
        return "no commit"
    (project.worktree / name).write_text(f"the work of {task}\n", encoding="utf-8")
    return project.repo.commit_all(project.worktree, f"feat: the work of {task}", name)


def head(project: Project) -> str:
    """The sha of HEAD in the worktree of S-0001, or no worktree without one."""
    if project.worktree not in project.repo.worktrees:
        return "no worktree"
    return project.repo.head(project.worktree).sha


@pytest.fixture(scope="module")
def moves(project: Project) -> dict[str, Any]:
    """Each step of the session by its name: a reply, an outcome or a sha, in the order run."""
    session = Session(project)
    tree = str(project.worktree)
    step: dict[str, Any] = {}
    session.request("initialize", {"protocolVersion": "2025-11-25", "capabilities": {}})
    session.send({"jsonrpc": "2.0", "method": "notifications/initialized"})
    step["started"] = session.call(
        "start", directory=str(project.path), id="S-0001", agent="sonnet-a1"
    )
    step["written"] = cli(project, *ADD_SECOND)
    step["task"] = session.call("start", directory=tree, id="T-0001")
    step["noted"] = session.call(
        "note", directory=tree, id="S-0001", kind="progress", text="red: a test"
    )
    step["work"] = committed(project, "work.txt", "T-0001")
    step["completed"] = session.call("complete", directory=tree, id="T-0001", commit=step["work"])
    step["second"] = session.call("start", directory=tree, id="T-0002")
    step["more"] = committed(project, "more.txt", "T-0002")
    step["refused"] = session.call("complete", directory=tree, id="T-0002", commit=step["more"])
    step["after"] = head(project)
    tools = session.request("tools/list", {}).get("result", {}).get("tools", [])
    step["listed"] = [tool.get("name") for tool in tools]
    step["ended"] = session.close()
    return {**step, "lines": session.lines, "requests": session.requests}


def text(reply: dict[str, Any]) -> str:
    """The text of the first content of the result of the reply; empty when there is none."""
    content = reply.get("result", {}).get("content") or [{}]
    return content[0].get("text", "")


def subjects(project: Project, name: str) -> list[str]:
    """The messages of the commits of the branch or main, the newest first."""
    return [message for _, message in project.repo.subjects(name)][::-1]


def test_the_start_answers_started_s_0001(moves: dict[str, Any]) -> None:
    assert text(moves["started"]).partition("\n")[0] == "started S-0001"


def test_the_start_of_the_task_answers_its_line(moves: dict[str, Any]) -> None:
    assert text(moves["task"]) == "started T-0001 of S-0001\n"


def test_the_note_answers_noted_s_0001(moves: dict[str, Any]) -> None:
    assert text(moves["noted"]) == "noted S-0001\n"


def test_the_complete_answers_its_line_at_the_commit(moves: dict[str, Any]) -> None:
    assert text(moves["completed"]) == f"completed T-0001 of S-0001 at {moves['work']}\n"


def test_the_start_is_committed_on_main(moves: dict[str, Any], project: Project) -> None:
    assert "fgraph: start S-0001 in the record" in subjects(project, "main")


def test_the_moves_of_the_tasks_are_committed_on_the_branch(
    moves: dict[str, Any], project: Project
) -> None:
    branch = project.repo.worktrees[project.worktree]
    records = [subject for subject in subjects(project, branch) if subject.startswith("fgraph:")]
    assert records[:4] == [
        "fgraph: start T-0002 of S-0001 in the record",
        "fgraph: complete T-0001 of S-0001 in the record",
        "fgraph: note S-0001 in the record",
        "fgraph: start T-0001 of S-0001 in the record",
    ]


def test_the_refused_complete_is_a_tool_error(moves: dict[str, Any]) -> None:
    assert moves["refused"].get("result", {}).get("isError") is True


def test_the_refused_complete_holds_its_one_line(moves: dict[str, Any]) -> None:
    assert moves["refused"].get("result", {}).get("content") == [{"type": "text", "text": REFUSAL}]


def test_the_refused_complete_commits_nothing(moves: dict[str, Any]) -> None:
    assert moves["after"] == moves["more"]


def test_the_refused_complete_leaves_the_worktree_clean(
    moves: dict[str, Any], project: Project
) -> None:
    assert project.repo.uncommitted(project.worktree) == []


def test_every_line_of_stdout_is_a_reply(moves: dict[str, Any]) -> None:
    assert [parsed(line).get("jsonrpc") for line in moves["lines"]] == ["2.0"] * moves["requests"]


def test_the_moves_are_listed(moves: dict[str, Any]) -> None:
    assert sorted(set(moves["listed"]) & set(MOVES)) == MOVES


def test_the_server_exits_with_zero_when_its_input_closes(moves: dict[str, Any]) -> None:
    assert moves["ended"].status == 0


def test_a_write_on_main_while_the_server_runs_is_not_refused(moves: dict[str, Any]) -> None:
    assert moves["written"].status == 0


def test_main_holds_no_commit_of_a_move_of_a_task(moves: dict[str, Any], project: Project) -> None:
    assert "fgraph: start T-0001 of S-0001 in the record" not in subjects(project, "main")
