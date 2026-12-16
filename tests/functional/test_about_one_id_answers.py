"""The criterion of U-0123: fgraph about of one id prints the bytes it printed before the change.

Run end to end on a record in the fake of the port of git, tests/functional/fake_git.py, holding
one work item, one term and one file; the bytes are those the parent of the Upkeep prints, pinned
as literals. The dates are those of the clock of the run, so no date is left to the fixture.
"""

import json

import pytest

from flowgraph.cli import read_config
from tests.functional.command import Outcome, fgraph_on_fake, mcp_session
from tests.functional.fake_git import FakeGit

pytestmark = pytest.mark.functional

CRITERION = ("--given", "a state", "--when", "an action", "--then", "another")
RECORD = [
    ["add", "term", "gate", "--means", "a check before a landing"],
    ["add", "story", "the first title", *CRITERION, "--about", "gate"],
    [
        "note",
        "S-0001",
        "--decision",
        "the work holds no state",
        "--mark",
        "standing",
        "--about",
        "gate",
        "--governs",
        "work.txt",
    ],
]

ITEM_TEXT = (
    "S-0001  the first title\n"
    "  terms (1)\n"
    "    gate  a check before a landing\n"
    "  knowledge (1)\n"
    "    decision  2026-01-01 UTC  S-0001#1  the work holds no state  (standing)"
    "  (about gate)  (governs work.txt)\n"
)
ITEM_JSON = """{
  "amended_by": [],
  "amends": [],
  "depended_on_by": [],
  "depends_on": [],
  "feature": [],
  "filed_during": [],
  "filed_here": [],
  "id": "S-0001",
  "kind": "story",
  "knowledge": [
    {
      "about": [
        "gate"
      ],
      "governs": [
        "work.txt"
      ],
      "kind": "decision",
      "mark": "standing",
      "noted": "2026-01-01T00:00:00+00:00",
      "ref": "S-0001#1",
      "side": null,
      "superseded_by": [],
      "supersedes": [],
      "text": "the work holds no state"
    }
  ],
  "superseded_by": [],
  "supersedes": [],
  "terms": [
    {
      "meaning": "a check before a landing",
      "name": "gate"
    }
  ],
  "title": "the first title",
  "types": null
}
"""
TERM_TEXT = (
    "gate\n"
    "  means  a check before a landing\n"
    "  added  2026-01-01 UTC\n"
    "  items  S-0001\n"
    "  knowledge\n"
    "    decision  2026-01-01 UTC  S-0001#1  the work holds no state  (standing)"
    "  (about gate)  (governs work.txt)\n"
)
TERM_JSON = """{
  "added": "2026-01-01T00:00:00+00:00",
  "files": [],
  "is_a": [],
  "items": [
    {
      "id": "S-0001",
      "via": null
    }
  ],
  "kind": "term",
  "kinds": [],
  "knowledge": [
    {
      "about": [
        "gate"
      ],
      "governs": [
        "work.txt"
      ],
      "item": "S-0001",
      "kind": "decision",
      "mark": "standing",
      "noted": "2026-01-01T00:00:00+00:00",
      "ref": "S-0001#1",
      "side": null,
      "supersedes": [],
      "text": "the work holds no state",
      "via": null
    }
  ],
  "meaning": "a check before a landing",
  "model": [],
  "name": "gate",
  "part_of": [],
  "parts": []
}
"""
FILE_TEXT = (
    "Governed by\n  decision  2026-01-01 UTC  S-0001#1  the work holds no state  (standing)\n"
)
FILE_JSON = """{
  "governed_by": [
    {
      "about": [
        "gate"
      ],
      "governs": [
        "work.txt"
      ],
      "item": "S-0001",
      "kind": "decision",
      "mark": "standing",
      "noted": "2026-01-01T00:00:00+00:00",
      "ref": "S-0001#1",
      "side": null,
      "supersedes": [],
      "text": "the work holds no state"
    }
  ],
  "kind": "file",
  "path": "work.txt",
  "terms": [],
  "touched_by": []
}
"""
JSON = ["--format", "json"]
CASES = [
    pytest.param("S-0001", [], ITEM_TEXT, id="item-text"),
    pytest.param("S-0001", JSON, ITEM_JSON, id="item-json"),
    pytest.param("gate", [], TERM_TEXT, id="term-text"),
    pytest.param("gate", JSON, TERM_JSON, id="term-json"),
    pytest.param("work.txt", [], FILE_TEXT, id="file-text"),
    pytest.param("work.txt", JSON, FILE_JSON, id="file-json"),
]


@pytest.fixture(scope="module")
def repo(tmp_path_factory: pytest.TempPathFactory) -> FakeGit:
    """A repository holding work.txt, with the record of one work item, one term and one line."""
    repo = FakeGit(tmp_path_factory.mktemp("about-one-id").resolve() / "project")
    (repo.checkout / "work.txt").write_text("the work\n", encoding="utf-8")
    for argv in RECORD:
        outcome = fgraph_on_fake(argv, repo.checkout, repo)
        assert outcome.status == 0, f"{' '.join(argv)}: {outcome.err}"
    return repo


def about(repo: FakeGit, item: str, extra: list[str]) -> Outcome:
    """The outcome of fgraph about the item with the extra arguments, run in the checkout."""
    return fgraph_on_fake(["about", item, *extra], repo.checkout, repo)


class TestTheCommandPrintsItsBytes:
    @pytest.mark.parametrize(("item", "extra", "expected"), CASES)
    def test_it_prints_the_bytes_the_parent_prints(
        self, repo: FakeGit, item: str, extra: list[str], expected: str
    ) -> None:
        assert about(repo, item, extra).out == expected

    @pytest.mark.parametrize(("item", "extra", "expected"), CASES)
    def test_its_error_stream_is_empty(
        self, repo: FakeGit, item: str, extra: list[str], expected: str
    ) -> None:
        assert about(repo, item, extra).err == ""


class TestTheToolAnswersTheJsonOfTheCommand:
    @pytest.mark.parametrize(("item", "expected"), [("gate", TERM_JSON), ("work.txt", FILE_JSON)])
    def test_the_tool_text_is_the_json_the_command_prints(
        self, repo: FakeGit, item: str, expected: str
    ) -> None:
        messages = [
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
            {
                "jsonrpc": "2.0",
                "id": 1,
                "method": "tools/call",
                "params": {
                    "name": "about",
                    "arguments": {"directory": str(repo.checkout), "id": item},
                },
            },
        ]
        sent = "".join(json.dumps(each) + "\n" for each in messages)
        done = mcp_session(sent, repo.checkout, open_git=repo.open_git, load_config=read_config)
        replies = {json.loads(line).get("id"): json.loads(line) for line in done.out.splitlines()}
        assert replies[1]["result"]["content"] == [{"type": "text", "text": expected}]
        assert about(repo, item, JSON).out == expected
