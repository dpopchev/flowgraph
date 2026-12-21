"""The criterion of B-0251: the tools commit and complete of fgraph mcp answer what a check printed.

Run as a process, the steps of the Bug as they are written: a record made by fgraph init in a git
repository, a Story with a Task whose check prints a line on each stream and fails, the Task
started in the worktree of its Story, then the call of a tool sent to fgraph mcp, and the command
line run for the same Task. The process is started by name, so the file is an entry of
PROCESS_TESTS (tests/conftest.py). The git identity comes from the environment of the runs, never
from git config.
"""

import json
import os
import subprocess
import sys
from dataclasses import dataclass
from functools import partial
from pathlib import Path

import pytest

pytestmark = pytest.mark.functional

FGRAPH = [sys.executable, "-m", "flowgraph.entry"]
IDENTITY = {
    **os.environ,
    "GIT_AUTHOR_NAME": "t",
    "GIT_AUTHOR_EMAIL": "t@t",
    "GIT_COMMITTER_NAME": "t",
    "GIT_COMMITTER_EMAIL": "t@t",
}
CHECK = "echo detail-out; echo detail-err >&2; false"
MANY = "seq 1 30; false"


def refusal(verb: str) -> str:
    return f'fgraph: error: T-0001 cannot {verb}: its check "{CHECK}" exited with status 1'


@dataclass(frozen=True)
class Seen:
    """What a tool answered, what the server wrote to stderr, and the command line."""

    text: str
    is_error: bool
    server_err: str
    line_out: str
    line_err: str
    line_status: int


def message(identifier: int, method: str, params: dict[str, object]) -> str:
    return json.dumps({"jsonrpc": "2.0", "id": identifier, "method": method, "params": params})


def seen_through(root: Path, check: str, tool: str) -> Seen:
    """The steps of the Bug on a throwaway repository under root, the Task checking by check."""
    run = partial(subprocess.run, check=True, capture_output=True, text=True, env=IDENTITY)
    run(["git", "init", "-q", "-b", "main"], cwd=root)
    run(["git", "commit", "-q", "--allow-empty", "-m", "init"], cwd=root)
    run([*FGRAPH, "init"], cwd=root)
    run([*FGRAPH, "config", "set", "development.enabled", "true"], cwd=root)
    story = ["add", "story", "Writes a file", "--given", "g", "--when", "w", "--then", "t"]
    run([*FGRAPH, *story, "--complexity", "low"], cwd=root)
    task = ["add", "task", "Write q.txt", "--parent", "S-0001", "--output", "created: q.txt"]
    run([*FGRAPH, *task, "--check", check, "--description", "Changes q.txt."], cwd=root)
    started = run([*FGRAPH, "start", "S-0001"], cwd=root)
    branch = next(each for each in started.stdout.splitlines() if each.startswith("branch "))
    where = Path(branch.split(" in ", 1)[1])
    run([*FGRAPH, "start", "T-0001"], cwd=where)
    (where / "q.txt").write_text("hello\n", encoding="utf-8")
    init = {
        "protocolVersion": "2024-11-05",
        "capabilities": {},
        "clientInfo": {"name": "steps", "version": "1"},
    }
    arguments = {"directory": str(where), "id": "T-0001", "message": "feat: write q"}
    if tool == "complete":
        arguments = {"directory": str(where), "id": "T-0001", "commit": "HEAD"}
    lines = [
        message(1, "initialize", init),
        json.dumps({"jsonrpc": "2.0", "method": "notifications/initialized"}),
        message(2, "tools/call", {"name": tool, "arguments": arguments}),
    ]
    served = run([*FGRAPH, "mcp"], cwd=where, input="\n".join(lines) + "\n")
    reply = json.loads(served.stdout.splitlines()[1])["result"]
    line = subprocess.run(
        [*FGRAPH, "commit", "T-0001", "--message", "feat: write q"],
        cwd=where,
        capture_output=True,
        text=True,
        env=IDENTITY,
        check=False,
    )
    return Seen(
        "".join(each["text"] for each in reply["content"]),
        reply["isError"],
        served.stderr,
        line.stdout,
        line.stderr,
        line.returncode,
    )


@pytest.fixture(scope="module")
def printed(tmp_path_factory: pytest.TempPathFactory) -> Seen:
    return seen_through(tmp_path_factory.mktemp("printed"), CHECK, "commit")


@pytest.fixture(scope="module")
def many(tmp_path_factory: pytest.TempPathFactory) -> Seen:
    return seen_through(tmp_path_factory.mktemp("many"), MANY, "commit")


@pytest.fixture(scope="module")
def completed(tmp_path_factory: pytest.TempPathFactory) -> Seen:
    return seen_through(tmp_path_factory.mktemp("completed"), CHECK, "complete")


def test_fgraph_mcp_commit_answers_the_lines_the_check_printed_then_the_refusal(
    printed: Seen,
) -> None:
    assert printed.text.splitlines() == ["detail-out", "detail-err", refusal("commit")]
    assert printed.is_error is True


def test_fgraph_mcp_commit_writes_nothing_of_the_check_to_the_server_stderr(printed: Seen) -> None:
    assert printed.server_err == ""


def test_fgraph_mcp_commit_answers_the_last_20_lines_of_a_check_that_prints_many(
    many: Seen,
) -> None:
    lines = many.text.splitlines()
    assert lines[:2] == ["11", "12"]
    assert len(lines) == 20 + 1


def test_fgraph_mcp_complete_answers_the_lines_the_check_printed_then_the_refusal(
    completed: Seen,
) -> None:
    assert completed.text.splitlines() == ["detail-out", "detail-err", refusal("complete")]
    assert completed.is_error is True


def test_the_command_line_prints_the_check_then_the_refusal_as_it_did(printed: Seen) -> None:
    assert printed.line_out == "detail-out\n"
    assert printed.line_err.splitlines()[0] == "detail-err"
    assert printed.line_status == 2
    assert printed.line_err.splitlines()[-1] == refusal("commit")
