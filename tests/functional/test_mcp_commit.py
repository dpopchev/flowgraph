"""The criterion of S-0164: an agent commits the work of its started Task through fgraph mcp.

Run end to end in process, `fgraph mcp`, on the fake git of tests/functional/fake_git.py with the
development on: a Story is started on main, its Task is started in the worktree of the Story, and
the tool commit is called there. Its reply is the line fgraph commit prints, or its one line of
refusal as a tool error.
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
    *("add", "story", "Raise the commits of fgraph from 0 to 1"),
    *("--given", "a state", "--when", "an action", "--then", "another"),
]
ADD_TASK = [
    *("add", "task", "a task title", "--parent", "S-0001"),
    *("--output", "changed: work.txt", "--check", "test -f work.txt"),
]
LEAF = "S-0001-raise-the-commits-of"
REFUSAL = (
    "fgraph: error: T-0001 cannot commit: its brief does not name other.txt -- "
    "nothing is committed; take each back or have the brief name it"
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
    """A repository whose first commit turns the development on, a Story with its Task planned."""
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


def head(project: Project) -> str:
    """The sha of HEAD in the worktree, or no worktree when there is none."""
    if project.worktree not in project.repo.worktrees:
        return "no worktree"
    return project.repo.head(project.worktree).sha


@pytest.fixture(scope="module")
def commits(project: Project) -> dict[str, Any]:
    """Each step of the session by its name: a reply, an outcome or a sha, in the order run."""
    session = Session(project)
    tree = str(project.worktree)
    step: dict[str, Any] = {}
    session.request("initialize", {"protocolVersion": "2025-11-25", "capabilities": {}})
    session.send({"jsonrpc": "2.0", "method": "notifications/initialized"})
    session.call("start", directory=str(project.path), id="S-0001", agent="sonnet-a1")
    session.call("start", directory=tree, id="T-0001")
    if project.worktree.is_dir():
        (project.worktree / "work.txt").write_text("the work of T-0001\n", encoding="utf-8")
        (project.worktree / "other.txt").write_text("not named\n", encoding="utf-8")
    before = head(project)
    step["refused"] = session.call(
        "commit", directory=tree, id="T-0001", message="feat: the work of T-0001"
    )
    step["after"] = head(project)
    if project.worktree.is_dir():
        (project.worktree / "other.txt").unlink()
    step["committed"] = session.call(
        "commit", directory=tree, id="T-0001", message="feat: the work of T-0001"
    )
    step["at"] = head(project)
    tools = session.request("tools/list", {}).get("result", {}).get("tools", [])
    step["listed"] = [tool.get("name") for tool in tools]
    schema = next((tool for tool in tools if tool.get("name") == "commit"), {})
    step["required"] = sorted(schema.get("inputSchema", {}).get("required", []))
    step["ended"] = session.close()
    return {**step, "before": before, "lines": session.lines, "requests": session.requests}


def test_the_refused_commit_holds_its_one_line(commits: dict[str, Any]) -> None:
    assert commits["refused"].get("result", {}).get("content") == [
        {"type": "text", "text": REFUSAL}
    ]


def test_the_refused_commit_is_a_tool_error(commits: dict[str, Any]) -> None:
    assert commits["refused"].get("result", {}).get("isError") is True


def test_the_commit_answers_its_line_at_its_sha(commits: dict[str, Any]) -> None:
    assert text(commits["committed"]) == f"committed T-0001 of S-0001 at {commits['at']}\n"


def test_the_commit_has_the_subject_with_the_ids(commits: dict[str, Any], project: Project) -> None:
    subject = project.repo.head(project.worktree).message
    assert subject == "feat: the work of T-0001 (S-0001, T-0001)"


def test_the_commit_holds_the_named_file_alone(commits: dict[str, Any], project: Project) -> None:
    sha = project.repo.head(project.worktree).sha
    assert project.repo.changed_files(sha) == ["work.txt"]


def test_the_worktree_is_left_clean(commits: dict[str, Any], project: Project) -> None:
    assert project.repo.uncommitted(project.worktree) == []


def test_the_commit_is_listed(commits: dict[str, Any]) -> None:
    assert "commit" in commits["listed"]


def test_the_commit_requires_its_directory_id_and_message(commits: dict[str, Any]) -> None:
    assert commits["required"] == ["directory", "id", "message"]


def test_a_refusal_commits_nothing(commits: dict[str, Any]) -> None:
    assert commits["after"] == commits["before"]


def test_every_line_of_stdout_is_a_reply(commits: dict[str, Any]) -> None:
    assert [parsed(line).get("jsonrpc") for line in commits["lines"]] == ["2.0"] * commits[
        "requests"
    ]


def test_the_server_exits_with_zero_when_its_input_closes(commits: dict[str, Any]) -> None:
    assert commits["ended"].status == 0
