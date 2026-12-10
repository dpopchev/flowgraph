"""The criterion of S-0266: fgraph about TERM --through lists the live lines about a term.

Run end to end through `run` on a record in a temporary directory; the lines are those about the
term and about each term it is a kind of or part of, each with the files it governs.
"""

import json
from pathlib import Path
from typing import Any

import pytest

from tests.functional.command import fgraph

pytestmark = pytest.mark.functional

CRITERION = ("--given", "a state", "--when", "an action", "--then", "another")
RECORD = (
    ["add", "term", "gate", "--means", "a check before a landing"],
    ["add", "term", "lane", "--means", "a path of work at one time"],
    ["add", "term", "other", "--means", "a word nothing reaches"],
    ["add", "term", "silent", "--means", "a word no line is about"],
    ["relate", "gate", "part-of", "lane"],
    ["add", "story", "the first title", *CRITERION],
    ["note", "S-0001", "--decision", "the gate holds a state", "--about", "gate"],
    ["note", "S-0001", "--decision", "the lane is one path", "--about", "lane"],
    ["note", "S-0001", "--finding", "the gate may hold", "--about", "gate", "--mark", "open"],
    [
        "note",
        "S-0001",
        "--decision",
        "the gate holds no state",
        "--about",
        "gate",
        "--governs",
        "src/gate.py",
        "--supersedes",
        "S-0001#1",
    ],
    ["note", "S-0001", "--decision", "the other is apart", "--about", "other"],
)
TEXT = (
    "Governed by\n"
    "  decision  2026-01-01 UTC  S-0001#4  the gate holds no state  (governs src/gate.py)\n"
    "  decision  2026-01-01 UTC  S-0001#2  the lane is one path\n"
    "Terms\n"
    "  lane  a path of work at one time  (gate part of lane)\n"
)


@pytest.fixture
def record(tmp_path: Path) -> Path:
    """A term part of a second, lines about each, one superseded, one open, one about a third."""
    for argv in RECORD:
        assert fgraph(argv, tmp_path).status == 0
    return tmp_path


def as_json(record: Path) -> dict[str, Any]:
    """The document `fgraph about gate --through --format json` prints."""
    return json.loads(fgraph(["about", "gate", "--through", "--format", "json"], record).out)


def test_the_text_lists_the_live_lines_of_the_term_and_of_the_term_above(record: Path) -> None:
    assert fgraph(["about", "gate", "--through"], record).out == TEXT


def test_the_json_lists_the_live_lines_alone(record: Path) -> None:
    assert [part["ref"] for part in as_json(record)["governed_by"]] == ["S-0001#4", "S-0001#2"]


def test_the_json_lists_the_files_a_line_governs(record: Path) -> None:
    assert as_json(record)["governed_by"][0]["governs"] == ["src/gate.py"]


def test_the_json_lists_the_terms_above_with_their_edges(record: Path) -> None:
    assert as_json(record)["terms"] == [
        {
            "from": "gate",
            "meaning": "a path of work at one time",
            "name": "lane",
            "relation": "part of",
        }
    ]


def test_the_json_holds_five_keys(record: Path) -> None:
    assert sorted(as_json(record)) == ["governed_by", "items", "kind", "name", "terms"]


def test_a_term_with_no_line_is_said_so_in_one_line(record: Path) -> None:
    assert fgraph(["about", "silent", "--through"], record).out == (
        "no live line of the record is about silent\n"
    )
