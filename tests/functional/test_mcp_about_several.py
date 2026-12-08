"""The criterion of S-0226: the tool about takes several ids and answers as the command does.

Run end to end as a real process, `fgraph mcp`, on a record in a real git repository in a
temporary directory, where a standing line governs work.txt and is about gate, an open line is
about gate and work.new.txt is not in the repository.
"""

import json
import os
import subprocess
import sys
from collections.abc import Iterator, Sequence
from pathlib import Path
from typing import Any

import pytest

from tests.functional.command import fgraph_on_git as fgraph

pytestmark = pytest.mark.functional

IDENTITY = {
    "GIT_AUTHOR_NAME": "a developer",
    "GIT_AUTHOR_EMAIL": "developer@example.com",
    "GIT_COMMITTER_NAME": "a developer",
    "GIT_COMMITTER_EMAIL": "developer@example.com",
}
CRITERION = ("--given", "a state", "--when", "an action", "--then", "another")
IDS = ["work.txt", "lane", "work.new.txt"]
RECORD = [
    ["add", "term", "gate", "--means", "a check before a landing"],
    ["add", "term", "lane", "--means", "a path of work at one time"],
    ["relate", "gate", "part-of", "lane"],
    ["add", "story", "the first title", *CRITERION],
    [
        *("note", "S-0001", "--decision", "the work holds no state", "--mark", "standing"),
        *("--about", "gate", "--governs", "work.txt"),
    ],
    [
        "note",
        "S-0001",
        "--finding",
        "the work may hold a lock",
        "--about",
        "gate",
        "--mark",
        "open",
    ],
]


@pytest.fixture(scope="module")
def checkout(tmp_path_factory: pytest.TempPathFactory) -> Iterator[Path]:
    """A git repository holding work.txt, with the record of a standing and an open line."""
    base = tmp_path_factory.mktemp("mcp-about-several").resolve()
    path = base / "project"
    path.mkdir()
    (base / "gitconfig").touch()
    with pytest.MonkeyPatch.context() as environment:
        for name, value in IDENTITY.items():
            environment.setenv(name, value)
        environment.setenv("GIT_CONFIG_GLOBAL", str(base / "gitconfig"))
        environment.setenv("GIT_CONFIG_NOSYSTEM", "1")
        subprocess.run(["git", "init", "--quiet", "--initial-branch", "main"], cwd=path, check=True)
        (path / "work.txt").write_text("the work\n", encoding="utf-8")
        for argv in RECORD:
            outcome = fgraph(argv, path)
            assert outcome.status == 0, f"{' '.join(argv)}: {outcome.err}"
        yield path


def message(id_: int, method: str, params: dict[str, Any]) -> dict[str, Any]:
    """A request of the session under that id."""
    return {"jsonrpc": "2.0", "id": id_, "method": method, "params": params}


@pytest.fixture(scope="module")
def session(checkout: Path) -> dict[Any, dict[str, Any]]:
    """The replies of a session that calls about with the ids as a list, with through."""
    arguments = {"directory": str(checkout), "id": IDS, "through": True}
    sent: Sequence[dict[str, Any]] = (
        message(
            0,
            "initialize",
            {
                "protocolVersion": "2025-11-25",
                "capabilities": {},
                "clientInfo": {"name": "a-client", "version": "1"},
            },
        ),
        {"jsonrpc": "2.0", "method": "notifications/initialized"},
        message(1, "tools/call", {"name": "about", "arguments": arguments}),
    )
    done = subprocess.run(
        [sys.executable, "-m", "flowgraph.cli", "mcp"],
        cwd=checkout,
        env={
            **os.environ,
            "GIT_CONFIG_GLOBAL": str(checkout.parent / "gitconfig"),
            "GIT_CONFIG_NOSYSTEM": "1",
            **IDENTITY,
        },
        input="".join(json.dumps(each) + "\n" for each in sent),
        capture_output=True,
        text=True,
        timeout=60,
    )
    replies: dict[Any, dict[str, Any]] = {}
    for line in done.stdout.splitlines():
        reply = json.loads(line)
        replies[reply.get("id")] = reply
    return replies


def document(session: dict[Any, dict[str, Any]]) -> Any:
    """The JSON document the call answered, parsed from its one text."""
    return json.loads(session[1]["result"]["content"][0]["text"])


def test_the_answer_is_the_json_the_command_prints(
    checkout: Path, session: dict[Any, dict[str, Any]]
) -> None:
    printed = fgraph(["about", *IDS, "--through", "--format", "json"], checkout).out
    assert session[1]["result"]["content"] == [{"type": "text", "text": printed}]


def test_the_answer_holds_the_standing_line_once(session: dict[Any, dict[str, Any]]) -> None:
    assert [line["ref"] for line in document(session)["governed_by"]] == ["S-0001#1"]


def test_the_answer_holds_the_terms_the_line_reaches(session: dict[Any, dict[str, Any]]) -> None:
    assert [term["name"] for term in document(session)["terms"]] == ["gate", "lane"]


def test_the_answer_names_the_path_not_in_the_repository(
    session: dict[Any, dict[str, Any]],
) -> None:
    assert document(session)["missing"] == ["work.new.txt"]
