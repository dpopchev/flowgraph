"""The criterion of S-0226: the tool about takes several ids and answers as the command does.

Run end to end in process, `fgraph mcp`, on a record in the fake git of
tests/functional/fake_git.py, where a standing line governs work.txt and is about gate, an open
line is about gate and src/work.new.txt is not in the repository.
"""

import json
from collections.abc import Sequence
from typing import Any

import pytest

from flowgraph.cli import read_config
from tests.functional.command import fgraph_on_fake, mcp_session
from tests.functional.fake_git import FakeGit

pytestmark = pytest.mark.functional

CRITERION = ("--given", "a state", "--when", "an action", "--then", "another")
IDS = ["work.txt", "lane", "src/work.new.txt"]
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
def repo(tmp_path_factory: pytest.TempPathFactory) -> FakeGit:
    """A repository holding work.txt, with the record of a standing and an open line."""
    repo = FakeGit(tmp_path_factory.mktemp("mcp-about-several").resolve() / "project")
    (repo.checkout / "work.txt").write_text("the work\n", encoding="utf-8")
    for argv in RECORD:
        outcome = fgraph_on_fake(argv, repo.checkout, repo)
        assert outcome.status == 0, f"{' '.join(argv)}: {outcome.err}"
    return repo


def message(id_: int, method: str, params: dict[str, Any]) -> dict[str, Any]:
    """A request of the session under that id."""
    return {"jsonrpc": "2.0", "id": id_, "method": method, "params": params}


@pytest.fixture(scope="module")
def session(repo: FakeGit) -> dict[Any, dict[str, Any]]:
    """The replies of a session that calls about with the ids as a list, with through."""
    checkout = repo.checkout
    arguments = {"directory": str(repo.checkout), "id": IDS, "through": True}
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
    done = mcp_session(
        "".join(json.dumps(each) + "\n" for each in sent),
        checkout,
        open_git=repo.open_git,
        load_config=read_config,
    )
    replies: dict[Any, dict[str, Any]] = {}
    for line in done.out.splitlines():
        reply = json.loads(line)
        replies[reply.get("id")] = reply
    return replies


def document(session: dict[Any, dict[str, Any]]) -> Any:
    """The JSON document the call answered, parsed from its one text."""
    return json.loads(session[1]["result"]["content"][0]["text"])


def test_the_answer_is_the_json_the_command_prints(
    repo: FakeGit, session: dict[Any, dict[str, Any]]
) -> None:
    printed = fgraph_on_fake(
        ["about", *IDS, "--through", "--format", "json"], repo.checkout, repo
    ).out
    assert session[1]["result"]["content"] == [{"type": "text", "text": printed}]


def test_the_answer_holds_the_standing_line_once(session: dict[Any, dict[str, Any]]) -> None:
    assert [line["ref"] for line in document(session)["governed_by"]] == ["S-0001#1"]


def test_the_answer_holds_the_terms_the_line_reaches(session: dict[Any, dict[str, Any]]) -> None:
    assert [term["name"] for term in document(session)["terms"]] == ["gate", "lane"]


def test_the_answer_names_the_path_not_in_the_repository(
    session: dict[Any, dict[str, Any]],
) -> None:
    assert document(session)["missing"] == ["src/work.new.txt"]
