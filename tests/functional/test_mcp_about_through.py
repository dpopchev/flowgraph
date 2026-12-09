"""The criterion of S-0235: the tool about takes through and leaves out the history of a file.

Run end to end in process, `fgraph mcp`, on a record in the fake git of
tests/functional/fake_git.py: a standing line governs work.txt and a completed Story changed it.
"""

import json
from collections.abc import Sequence
from datetime import UTC, datetime
from typing import Any

import pytest

from flowgraph.cli import read_config
from tests.functional.command import fgraph_on_fake, mcp_session
from tests.functional.fake_git import FakeGit

pytestmark = pytest.mark.functional

NOW = datetime(2026, 1, 1, tzinfo=UTC)
CRITERION = ("--given", "a state", "--when", "an action", "--then", "another")
STORY_TITLE = "Raise the Stories fgraph lists from 0 to 1"
MEANING = "a check before a landing"
DECISION = "the work holds no state"
RECORD = [
    ["add", "term", "gate", "--means", MEANING],
    ["add", "story", STORY_TITLE, *CRITERION, "--about", "gate"],
    ["add", "task", "a task title", "--parent", "S-0001", "--output", "an output"],
    ["start", "S-0001"],
    ["start", "T-0001"],
]


def commit(repo: FakeGit, name: str, message: str, *more: str) -> str:
    """Write the file of that name, commit it and the files named after it; its sha."""
    (repo.checkout / name).write_text(f"{message}\n", encoding="utf-8")
    return repo.commit_all(repo.checkout, message, name, *more)


def made(argv: Sequence[str], repo: FakeGit) -> None:
    """Run the command and fail the arrangement when it does not exit with zero."""
    outcome = fgraph_on_fake(argv, repo.checkout, repo)
    assert outcome.status == 0, f"{' '.join(argv)}: {outcome.err}"


@pytest.fixture(scope="module")
def repo(tmp_path_factory: pytest.TempPathFactory) -> FakeGit:
    """A repository whose completed S-0001 changed work.txt, which a standing line governs."""
    repo = FakeGit(tmp_path_factory.mktemp("mcp-about-through").resolve() / "project")
    for argv in RECORD:
        made(argv, repo)
    task = commit(repo, "work.txt", "feat: do the work of the Task")
    made(["complete", "T-0001", "--commit", task], repo)
    (repo.checkout / "story.txt").write_text("the Story\n", encoding="utf-8")
    story = commit(repo, "work.txt", "feat: land the Story", "story.txt")
    made(["complete", "S-0001", "--commit", story], repo)
    made(
        ["note", "S-0001", "--decision", DECISION, "--about", "gate", "--governs", "work.txt"], repo
    )
    return repo


def call(id_: int, arguments: dict[str, object]) -> dict[str, object]:
    """A tools/call message of the tool about, with the arguments given."""
    return {
        "jsonrpc": "2.0",
        "id": id_,
        "method": "tools/call",
        "params": {"name": "about", "arguments": arguments},
    }


@pytest.fixture(scope="module")
def session(repo: FakeGit) -> dict[Any, dict[str, Any]]:
    """The replies of a session that calls about on work.txt with through, and without it."""
    directory = str(repo.checkout)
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
    done = mcp_session(
        "".join(json.dumps(message) + "\n" for message in sent),
        repo.checkout,
        open_git=repo.open_git,
        load_config=read_config,
    )
    replies: dict[Any, dict[str, Any]] = {}
    for line in done.out.splitlines():
        message = json.loads(line)
        replies[message.get("id")] = message
    return replies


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
    repo: FakeGit, session: dict[Any, dict[str, Any]]
) -> None:
    printed = fgraph_on_fake(
        ["about", "work.txt", "--format", "json", "--through"], repo.checkout, repo
    ).out
    assert session[1]["result"]["content"] == [{"type": "text", "text": printed}]


def test_without_through_the_answer_still_holds_touched_by(
    session: dict[Any, dict[str, Any]],
) -> None:
    assert [each["id"] for each in document(session, 2)["touched_by"]] == ["S-0001"]
