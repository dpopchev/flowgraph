"""The criterion of S-0165: an agent claims the first Backlog line that can start over fgraph mcp.

Run end to end in process, `fgraph mcp`, on the fake git of tests/functional/fake_git.py with the
development on and one planned Story in Backlog: the tool start is called on main with no id, and
the claim is committed on main and handed to the agent; a second start with nothing left to start
relays the one line that fgraph start --agent prints.
"""

import json
from typing import Any

import pytest

from flowgraph.cli import read_config
from tests.functional.command import Outcome, fgraph_on_fake, mcp_session
from tests.functional.fake_git import FakeGit

pytestmark = pytest.mark.functional

ADD_STORY = [
    *("add", "story", "Raise the claims of fgraph from 0 to 1"),
    *("--given", "a state", "--when", "an action", "--then", "another"),
]
ADD_TASK = [
    *("add", "task", "a task title", "--parent", "S-0001"),
    *("--output", "changed: work.txt", "--check", "true"),
]


def cli(repo: FakeGit, *argv: str) -> Outcome:
    """Run fgraph in the checkout of the repository, on its fake git."""
    return fgraph_on_fake(argv, repo.checkout, repo)


def last_line(outcome: Outcome) -> str:
    """The last line of the error output of the run; empty when there is none."""
    return (outcome.err.splitlines() or [""])[-1]


@pytest.fixture(scope="module")
def project(tmp_path_factory: pytest.TempPathFactory) -> FakeGit:
    """A repository whose first commit turns the development on, a Story with one Task planned."""
    repo = FakeGit(tmp_path_factory.mktemp("project") / "project")
    (repo.checkout / ".fgraph").mkdir()
    (repo.checkout / ".fgraph" / "config.toml").write_text(
        "[development]\nenabled = true\n", "utf-8"
    )
    repo.commit_all(repo.checkout, "chore: turn the development on")
    for argv in (ADD_STORY, ADD_TASK):
        assert cli(repo, *argv).status == 0
    return repo


def parsed(line: str) -> dict[str, Any]:
    """The JSON object of the line, or an empty one when it is none."""
    try:
        message = json.loads(line)
    except json.JSONDecodeError:
        return {}
    return message if isinstance(message, dict) else {}


def text(reply: dict[str, Any]) -> str:
    """The text of the first content of the result of the reply; empty when there is none."""
    content = reply.get("result", {}).get("content") or [{}]
    return content[0].get("text", "")


class Session:
    """fgraph mcp served in process on the repository: each request one line given, one read."""

    def __init__(self, project: FakeGit) -> None:
        self.project = project
        self.lines: list[str] = []
        self.requests = 0

    def served(self, message: dict[str, Any]) -> str:
        """The lines the server writes to the one line of the message; empty for a notification."""
        return mcp_session(
            json.dumps(message) + "\n",
            self.project.checkout,
            open_git=self.project.open_git,
            load_config=read_config,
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
        return mcp_session("", self.project.checkout)


@pytest.fixture(scope="module")
def claims(project: FakeGit) -> dict[str, Any]:
    """Each step of the session by its name: a reply, an outcome or a list, in the order run."""
    session = Session(project)
    step: dict[str, Any] = {}
    session.request("initialize", {"protocolVersion": "2025-11-25", "capabilities": {}})
    session.send({"jsonrpc": "2.0", "method": "notifications/initialized"})
    path = str(project.checkout)
    step["claimed"] = session.call("start", directory=path, agent="sonnet-a1")
    step["subjects"] = [message for _, message in project.subjects("main")]
    step["again"] = session.call("start", directory=path, agent="opus-b2")
    step["direct"] = cli(project, "start", "--agent", "opus-b2")
    step["shown"] = json.loads(cli(project, "show", "S-0001", "--format", "json").out)
    tools = session.request("tools/list", {}).get("result", {}).get("tools", [])
    step["listed"] = tools
    step["ended"] = session.close()
    return {**step, "lines": session.lines, "requests": session.requests}


def start_schema(claims: dict[str, Any]) -> dict[str, Any]:
    """The input schema of the tool start, as listed; empty when it is not listed."""
    for tool in claims["listed"]:
        if tool.get("name") == "start":
            return tool.get("inputSchema", {})
    return {}


def test_the_start_with_no_id_answers_started_s_0001(claims: dict[str, Any]) -> None:
    assert text(claims["claimed"]).partition("\n")[0] == "started S-0001"


def test_the_claim_is_committed_on_main_before_the_direct_start(claims: dict[str, Any]) -> None:
    assert "fgraph: start S-0001 in the record" in claims["subjects"]


def test_the_claim_hands_the_story_to_sonnet_a1(claims: dict[str, Any]) -> None:
    assert claims["shown"].get("agent") == "sonnet-a1"


def test_a_second_start_relays_the_line_of_the_command(claims: dict[str, Any]) -> None:
    content = claims["again"].get("result", {}).get("content")
    assert content == [{"type": "text", "text": last_line(claims["direct"])}]


def test_the_input_schema_of_start_requires_the_directory_alone(claims: dict[str, Any]) -> None:
    assert start_schema(claims).get("required") == ["directory"]


def test_every_line_of_stdout_is_a_reply(claims: dict[str, Any]) -> None:
    assert [parsed(line).get("jsonrpc") for line in claims["lines"]] == ["2.0"] * claims["requests"]


def test_the_server_exits_with_zero_when_its_input_closes(claims: dict[str, Any]) -> None:
    assert claims["ended"].status == 0
