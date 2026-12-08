"""The criterion of S-0235: the tool about takes through and leaves out the history of a file.

Run end to end as a real process, `fgraph mcp`, on a record in a real git repository in a temporary
directory, where a standing line governs work.txt and a completed Story changed it; the identity of
its commits comes from the environment and no git config is read.
"""

import json
import os
import subprocess
import sys
from collections.abc import Iterator, Sequence
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import pytest

from tests.functional.command import fgraph_on_git as fgraph

pytestmark = pytest.mark.functional

NOW = datetime(2026, 1, 1, tzinfo=UTC)
CRITERION = ("--given", "a state", "--when", "an action", "--then", "another")
STORY_TITLE = "Raise the Stories fgraph lists from 0 to 1"
MEANING = "a check before a landing"
DECISION = "the work holds no state"
IDENTITY = {
    "GIT_AUTHOR_NAME": "a developer",
    "GIT_AUTHOR_EMAIL": "developer@example.com",
    "GIT_COMMITTER_NAME": "a developer",
    "GIT_COMMITTER_EMAIL": "developer@example.com",
}
RECORD = [
    ["add", "term", "gate", "--means", MEANING],
    ["add", "story", STORY_TITLE, *CRITERION, "--about", "gate"],
    ["add", "task", "a task title", "--parent", "S-0001", "--output", "an output"],
    ["start", "S-0001"],
    ["start", "T-0001"],
]


def git(cwd: Path, *args: str) -> str:
    """The output of the git command run in cwd, stripped; fails the test on a non-zero exit."""
    done = subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True, text=True)
    return done.stdout.strip()


def commit(cwd: Path, name: str, message: str, *more: str) -> str:
    """Write the file of that name, commit it and the files named after it; its sha."""
    (cwd / name).write_text(f"{message}\n", encoding="utf-8")
    git(cwd, "add", name, *more)
    git(cwd, "commit", "--quiet", "--message", message)
    return git(cwd, "rev-parse", "HEAD")


def made(argv: Sequence[str], cwd: Path) -> None:
    """Run the command and fail the arrangement when it does not exit with zero."""
    outcome = fgraph(argv, cwd)
    assert outcome.status == 0, f"{' '.join(argv)}: {outcome.err}"


@pytest.fixture(scope="module")
def checkout(tmp_path_factory: pytest.TempPathFactory) -> Iterator[Path]:
    """A repository whose completed S-0001 changed work.txt, which a standing line governs."""
    base = tmp_path_factory.mktemp("mcp-about-through").resolve()
    path = base / "project"
    path.mkdir()
    empty = base / "gitconfig"
    empty.touch()
    with pytest.MonkeyPatch.context() as environment:
        for name, value in IDENTITY.items():
            environment.setenv(name, value)
        environment.setenv("GIT_CONFIG_GLOBAL", str(empty))
        environment.setenv("GIT_CONFIG_NOSYSTEM", "1")
        git(path, "init", "--quiet", "--initial-branch", "main")
        for argv in RECORD:
            made(argv, path)
        task = commit(path, "work.txt", "feat: do the work of the Task")
        made(["complete", "T-0001", "--commit", task], path)
        (path / "story.txt").write_text("the Story\n", encoding="utf-8")
        story = commit(path, "work.txt", "feat: land the Story", "story.txt")
        made(["complete", "S-0001", "--commit", story], path)
        made(
            ["note", "S-0001", "--decision", DECISION, "--about", "gate", "--governs", "work.txt"],
            path,
        )
        yield path


def call(id_: int, arguments: dict[str, object]) -> dict[str, object]:
    """A tools/call message of the tool about, with the arguments given."""
    return {
        "jsonrpc": "2.0",
        "id": id_,
        "method": "tools/call",
        "params": {"name": "about", "arguments": arguments},
    }


@pytest.fixture(scope="module")
def session(checkout: Path) -> Iterator[dict[Any, dict[str, Any]]]:
    """The replies of a session that calls about on work.txt with through, and without it."""
    directory = str(checkout)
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
        call(1, {"directory": directory, "id": "work.txt", "through": True}),
        call(2, {"directory": directory, "id": "work.txt"}),
    )
    environ = {
        **os.environ,
        "GIT_CONFIG_GLOBAL": str(checkout.parent / "gitconfig"),
        "GIT_CONFIG_NOSYSTEM": "1",
        **IDENTITY,
    }
    done = subprocess.run(
        [sys.executable, "-m", "flowgraph.cli", "mcp"],
        cwd=checkout,
        env=environ,
        input="".join(json.dumps(message) + "\n" for message in sent),
        capture_output=True,
        text=True,
        timeout=60,
    )
    replies: dict[Any, dict[str, Any]] = {}
    for line in done.stdout.splitlines():
        message = json.loads(line)
        replies[message.get("id")] = message
    yield replies


def document(session: dict[Any, dict[str, Any]], id_: int) -> Any:
    """The JSON document the call under that id answered, parsed from its one text."""
    content = session[id_]["result"]["content"]
    return json.loads(content[0]["text"])


def test_with_through_the_answer_holds_the_governing_lines(
    session: dict[Any, dict[str, Any]],
) -> None:
    lines = document(session, 1)["governed_by"]
    assert [(line["item"], line["text"]) for line in lines] == [("S-0001", DECISION)]


def test_with_through_the_answer_holds_the_terms(session: dict[Any, dict[str, Any]]) -> None:
    assert [term["name"] for term in document(session, 1)["terms"]] == ["gate"]


def test_with_through_the_answer_holds_no_touched_by(session: dict[Any, dict[str, Any]]) -> None:
    assert "touched_by" not in document(session, 1)


def test_with_through_the_answer_is_the_text_the_command_prints(
    checkout: Path, session: dict[Any, dict[str, Any]]
) -> None:
    printed = fgraph(["about", "work.txt", "--format", "json", "--through"], checkout).out
    assert session[1]["result"]["content"] == [{"type": "text", "text": printed}]


def test_without_through_the_answer_still_holds_touched_by(
    session: dict[Any, dict[str, Any]],
) -> None:
    assert [each["id"] for each in document(session, 2)["touched_by"]] == ["S-0001"]
