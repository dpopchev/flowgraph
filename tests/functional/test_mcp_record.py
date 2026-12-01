"""The criterion of S-0186: an agent closes a Feature and reads or sets the configuration, no shell.

Run end to end as a real process, `fgraph mcp`, on a git repository with the development on and
tagged v0.1.0, one Story landed and verified: the tools release, goal, config_show and config_set
are called on main and give what their commands give. The identity of every commit and tag comes
from the environment and no git config is read.
"""

import json
import os
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import pytest

pytestmark = pytest.mark.functional

IDENTITY = {
    "GIT_AUTHOR_NAME": "a developer",
    "GIT_AUTHOR_EMAIL": "developer@example.com",
    "GIT_COMMITTER_NAME": "a developer",
    "GIT_COMMITTER_EMAIL": "developer@example.com",
}
LEAF = "S-0001-raise-the-landings-of"
XFAIL = pytest.mark.xfail(
    strict=True, reason="S-0186: fgraph mcp serves no release, goal or configuration"
)


@dataclass(frozen=True)
class Outcome:
    """What one run of the command left: its exit status, its output and its error output."""

    status: int
    out: str
    err: str


@dataclass(frozen=True)
class Project:
    """A git repository on main holding a record, and its environment."""

    path: Path
    environ: dict[str, str]

    @property
    def worktree(self) -> Path:
        """The worktree of S-0001, beside the project."""
        return self.path.parent / f"{self.path.name}.worktrees" / LEAF


def git(cwd: Path, environ: dict[str, str], *args: str, check: bool = True) -> str:
    """The output of the git command run in cwd, stripped."""
    done = subprocess.run(
        ["git", *args], cwd=cwd, env=environ, check=check, capture_output=True, text=True
    )
    return done.stdout.strip()


def cli(project: Project, *argv: str, cwd: Path | None = None) -> Outcome:
    """Run fgraph as a process in the project, or in cwd, with its environment."""
    done = subprocess.run(
        [sys.executable, "-m", "flowgraph.cli", *argv],
        cwd=cwd or project.path,
        env=project.environ,
        capture_output=True,
        text=True,
        timeout=60,
    )
    return Outcome(done.returncode, done.stdout, done.stderr)


def repository(base: Path) -> Project:
    """A repository tagged v0.1.0 holding a landed and verified Story, a Feature and a Story."""
    path = base / "project"
    path.mkdir()
    empty = base / "gitconfig"
    empty.touch()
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
    git(path, environ, "tag", "--annotate", "--message", "release v0.1.0", "v0.1.0")
    made = Project(path, environ)
    story = ["add", "story", "Raise the landings of fgraph from 0 to 1"]
    story += ["--given", "a state", "--when", "an action", "--then", "another"]
    story += ["--complexity", "low"]
    task = ["add", "task", "a task title", "--parent", "S-0001"]
    task += ["--output", "changed: work.txt", "--check", "test -f work.txt"]
    second = ["add", "story", "the second story"]
    second += ["--given", "a state", "--when", "an action", "--then", "another"]
    second += ["--parent", "F-0001", "--complexity", "low"]
    steps = [
        ["config", "set", "development.driver", "agent"],
        story,
        task,
        ["start", "S-0001"],
    ]
    for argv in steps:
        assert cli(made, *argv).status == 0
    assert cli(made, "start", "T-0001", cwd=made.worktree).status == 0
    (made.worktree / "work.txt").write_text("the work of T-0001\n", "utf-8")
    git(made.worktree, environ, "add", "work.txt")
    git(made.worktree, environ, "commit", "--quiet", "--message", "feat: the work of T-0001")
    sha = git(made.worktree, environ, "rev-parse", "HEAD")
    assert cli(made, "complete", "T-0001", "--commit", sha, cwd=made.worktree).status == 0
    other = ["add", "task", "a task title", "--parent", "S-0002"]
    other += ["--output", "an output", "--check", "true"]
    closing = [
        ["land", "S-0001", "--message", "feat: land S-0001"],
        ["verify", "S-0001", "--yes", "it holds"],
        ["add", "feature", "a feature title", "--criterion", "a criterion"],
        second,
        other,
    ]
    for argv in closing:
        assert cli(made, *argv).status == 0
    return made


CALLS = (
    ("config_show", {}),
    ("goal", {"id": "F-0001"}),
    ("goal", {"id": "F-0001", "hours": "4"}),
    ("config_set", {"key": "status.backlog", "value": "3"}),
    ("release", {}),
    ("config_set", {"key": "status.none", "value": "1"}),
    ("release", {"version": "v0.2.0"}),
)


def messages(project: Path) -> str:
    """The messages an agent sends, one JSON a line: the handshake, the list and each call."""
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
    for number, (name, arguments) in enumerate(CALLS, start=2):
        params = {"name": name, "arguments": {"directory": str(project), **arguments}}
        sent.append({"jsonrpc": "2.0", "id": number, "method": "tools/call", "params": params})
    return "".join(json.dumps(message) + "\n" for message in sent)


@dataclass(frozen=True)
class Run:
    """A repository, what its commands printed before the session, the session and what followed."""

    project: Project
    shown: Outcome
    goal: Outcome
    goal4: Outcome
    session: Outcome
    refused_key: Outcome
    refused_tag: Outcome
    after: Outcome
    tag_kind: str


@pytest.fixture(scope="module")
def run(tmp_path_factory: pytest.TempPathFactory) -> Run:
    """Build the repository, the commands before the session, the session and the commands after."""
    made = repository(tmp_path_factory.mktemp("record"))
    shown = cli(made, "config", "show")
    goal = cli(made, "goal", "F-0001")
    goal4 = cli(made, "goal", "F-0001", "--hours", "4")
    done = subprocess.run(
        [sys.executable, "-m", "flowgraph.cli", "mcp"],
        cwd=made.path,
        env=made.environ,
        input=messages(made.path),
        capture_output=True,
        text=True,
        timeout=120,
    )
    session = Outcome(done.returncode, done.stdout, done.stderr)
    tag_kind = git(made.path, made.environ, "cat-file", "-t", "v0.2.0", check=False)
    return Run(
        made,
        shown,
        goal,
        goal4,
        session,
        cli(made, "config", "set", "status.none", "1"),
        cli(made, "release", "--version", "v0.2.0"),
        cli(made, "config", "show"),
        tag_kind,
    )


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


def last_line(outcome: Outcome) -> str:
    """The last line the command wrote to its error output."""
    return outcome.err.splitlines()[-1]


def one_text(line: str) -> list[dict[str, str]]:
    """The content of a result that holds that one text."""
    return [{"type": "text", "text": line}]


def schema(run: Run, name: str) -> dict[str, Any]:
    """The inputSchema of the tool of that name as tools/list gives it."""
    tools = result(run, 1).get("tools", [])
    return next((tool["inputSchema"] for tool in tools if tool["name"] == name), {})


def test_the_commands_before_the_session_exit_with_zero(run: Run) -> None:
    assert [run.shown.status, run.goal.status, run.goal4.status] == [0, 0, 0]


def test_a_refused_set_exits_with_two(run: Run) -> None:
    assert run.refused_key.status == 2


@XFAIL
def test_a_refused_release_exits_with_two(run: Run) -> None:
    assert run.refused_tag.status == 2


def test_the_session_exits_with_zero(run: Run) -> None:
    assert run.session.status == 0


@XFAIL
def test_the_four_tools_are_listed(run: Run) -> None:
    names = {tool["name"] for tool in result(run, 1).get("tools", [])}
    assert {"release", "goal", "config_show", "config_set"} <= names


@XFAIL
def test_config_show_gives_what_the_command_prints(run: Run) -> None:
    assert result(run, 2).get("content") == one_text(run.shown.out)


@XFAIL
def test_goal_gives_what_the_command_prints(run: Run) -> None:
    assert result(run, 3).get("content") == one_text(run.goal.out)


@XFAIL
def test_goal_with_hours_gives_what_the_command_prints(run: Run) -> None:
    assert result(run, 4).get("content") == one_text(run.goal4.out)


@XFAIL
def test_config_set_answers_the_line_of_the_set(run: Run) -> None:
    assert text(run, 5) == "set status.backlog = 3\n"


@XFAIL
def test_the_key_is_set(run: Run) -> None:
    assert "status.backlog = 3" in run.after.out.splitlines()


@XFAIL
def test_release_answers_the_tag_and_the_commit_it_tags(run: Run) -> None:
    short = git(run.project.path, run.project.environ, "rev-parse", "--short", "main")
    assert text(run, 6) == f"tagged v0.2.0 at {short}\n"


@XFAIL
def test_the_release_tag_is_annotated(run: Run) -> None:
    assert run.tag_kind == "tag"


@XFAIL
def test_a_refused_set_is_a_tool_error(run: Run) -> None:
    assert result(run, 7).get("isError") is True


@XFAIL
def test_a_refused_set_holds_its_one_line(run: Run) -> None:
    assert result(run, 7).get("content") == one_text(last_line(run.refused_key))


@XFAIL
def test_a_refused_release_holds_its_one_line(run: Run) -> None:
    assert result(run, 8).get("content") == one_text(last_line(run.refused_tag))


@XFAIL
@pytest.mark.parametrize(
    ("name", "required"),
    [
        ("release", ["directory"]),
        ("goal", ["directory", "id"]),
        ("config_show", ["directory"]),
        ("config_set", ["directory", "key", "value"]),
    ],
)
def test_each_tool_requires_its_arguments(run: Run, name: str, required: list[str]) -> None:
    assert schema(run, name).get("required") == required
