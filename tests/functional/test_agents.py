"""The criterion of S-0182: the page docs/agents.md sets an agent session on fgraph mcp.

Its sh blocks run in an empty directory, on a real git repository the page makes; a block fenced
json is the stdin of one run of fgraph mcp there, the messages a session sends. Claude Code is not
in a test: a command whose first word is claude is read and not run.
"""

import json
import os
import shutil
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import pytest

from tests.functional.page_commands import blocks, commands, script, split

pytestmark = pytest.mark.functional

AGENTS = Path(__file__).parents[2] / "docs" / "agents.md"
IDENTITY = {
    "GIT_AUTHOR_NAME": "a developer",
    "GIT_AUTHOR_EMAIL": "developer@example.com",
    "GIT_COMMITTER_NAME": "a developer",
    "GIT_COMMITTER_EMAIL": "developer@example.com",
}
XFAIL = pytest.mark.xfail(strict=True, reason="S-0182: docs/agents.md does not exist")


@dataclass(frozen=True)
class Outcome:
    """What one run left: its exit status and its output."""

    status: int
    out: str


@dataclass(frozen=True)
class Session:
    """The page, the statuses of the commands it ran and the outcome of its fgraph mcp run."""

    page: str
    statuses: list[int]
    served: Outcome


def environment(base: Path) -> dict[str, str]:
    """The environment of every run: no git configuration is read, fgraph is the console script."""
    empty = base / "gitconfig"
    empty.write_text("")
    bin_dir = str(Path(sys.executable).parent)
    path = os.pathsep.join([bin_dir, os.environ.get("PATH", "")])
    return {
        **os.environ,
        **IDENTITY,
        "GIT_CONFIG_GLOBAL": str(empty),
        "GIT_CONFIG_NOSYSTEM": "1",
        "PATH": path,
    }


@pytest.fixture(scope="module")
def session(tmp_path_factory: pytest.TempPathFactory) -> Session:
    path = tmp_path_factory.mktemp("agents")
    environ = environment(tmp_path_factory.mktemp("environment"))
    if shutil.which("fgraph", path=str(Path(sys.executable).parent)) is None:
        pytest.exit("no fgraph console script beside sys.executable: run uv sync", returncode=2)
    page = AGENTS.read_text() if AGENTS.is_file() else ""
    statuses: list[int] = []
    served = Outcome(0, "")
    stdin = ""
    for block in blocks(page):
        if block.fence == "sh":
            run = [c for c in commands(block.lines) if c.line.split()[:1] != ["claude"]]
            done = subprocess.run(
                ["sh", "-c", script(run)],
                cwd=path,
                env=environ,
                capture_output=True,
                text=True,
                timeout=120,
            )
            statuses += [status for status, _ in split(done.stdout)]
        elif block.fence == "json":
            stdin += "".join(line + "\n" for line in block.lines)
    done = subprocess.run(
        [sys.executable, "-m", "flowgraph.cli", "mcp"],
        cwd=path,
        env=environ,
        input=stdin,
        capture_output=True,
        text=True,
        timeout=60,
    )
    served = Outcome(done.returncode, done.stdout)
    return Session(page, statuses, served)


def parsed(line: str) -> dict[str, Any]:
    """The JSON object of the line, or an empty one when it is none."""
    try:
        message = json.loads(line)
    except json.JSONDecodeError:
        return {}
    return message if isinstance(message, dict) else {}


def replies(served: Outcome) -> dict[Any, dict[str, Any]]:
    """The replies of the server by the id they answer."""
    return {message.get("id"): message for message in map(parsed, served.out.splitlines())}


def text(served: Outcome, id_: int) -> str:
    """The text of the first content of the result of that id, or an empty one."""
    content = replies(served).get(id_, {}).get("result", {}).get("content", [])
    return content[0].get("text", "") if content else ""


def names(served: Outcome) -> list[str]:
    """The names of the tools of the reply to tools/list."""
    tools = replies(served).get(1, {}).get("result", {}).get("tools", [])
    return [tool["name"] for tool in tools]


@XFAIL
def test_the_commands_of_the_page_each_exit_0(session: Session) -> None:
    assert session.statuses == [0] * 5


@XFAIL
def test_the_page_holds_claude_mcp_add(session: Session) -> None:
    assert "claude mcp add fgraph -- fgraph mcp" in session.page


@XFAIL
def test_the_tools_brief_note_and_about_are_listed(session: Session) -> None:
    assert {"brief", "note", "about"} <= set(names(session.served))


@XFAIL
def test_the_brief_of_s_0001_is_its_json(session: Session) -> None:
    assert json.loads(text(session.served, 2))["id"] == "S-0001"


@XFAIL
def test_the_note_is_answered_noted(session: Session) -> None:
    assert text(session.served, 3) == "noted S-0001\n"


@XFAIL
def test_about_hello_sh_lists_the_line_that_governs_it(session: Session) -> None:
    assert json.loads(text(session.served, 4))["governed_by"][0]["governs"] == ["hello.sh"]


def test_every_tool_the_server_lists_is_named_in_the_page(session: Session) -> None:
    assert [n for n in names(session.served) if f"mcp__fgraph__{n}" not in session.page] == []


def test_the_server_ends_with_zero_when_its_input_closes(session: Session) -> None:
    assert session.served.status == 0
