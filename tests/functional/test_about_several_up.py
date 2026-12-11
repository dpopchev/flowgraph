"""The criterion of S-0273: fgraph about T1 T2 --through reads each asked term up, as one does.

Run end to end through `run` on a record in a temporary directory: lane is part of gate and bolt
is part of lane, each with a standing line about it.
"""

import json
from pathlib import Path

import pytest

from tests.functional.command import fgraph

pytestmark = pytest.mark.functional

CRITERION = ("--given", "a state", "--when", "an action", "--then", "another")
RECORD = (
    ["add", "term", "gate", "--means", "a check before a landing"],
    ["add", "term", "lane", "--means", "a gate of one work item"],
    ["add", "term", "bolt", "--means", "a part of a lane"],
    ["relate", "lane", "part-of", "gate"],
    ["relate", "bolt", "part-of", "lane"],
    ["add", "story", "the first title", *CRITERION],
    [
        "note",
        "S-0001",
        "--decision",
        "the gate holds no state",
        "--about",
        "gate",
        "--mark",
        "standing",
    ],
    [
        "note",
        "S-0001",
        "--decision",
        "the lane holds one item",
        "--about",
        "lane",
        "--mark",
        "standing",
    ],
    [
        "note",
        "S-0001",
        "--decision",
        "the bolt is one piece",
        "--about",
        "bolt",
        "--mark",
        "standing",
    ],
)


@pytest.fixture
def record(tmp_path: Path) -> Path:
    """A record with a standing line about each of gate, lane and bolt."""
    for argv in RECORD:
        assert fgraph(argv, tmp_path).status == 0
    return tmp_path


def refs(record: Path, *ids: str) -> list[str]:
    """The refs of the lines `fgraph about ID... --through` lists, newest first."""
    out = fgraph(["about", "--through", "--format", "json", *ids], record).out
    return [part["ref"] for part in json.loads(out)["governed_by"]]


def test_a_term_gives_the_lines_about_it_and_the_terms_above_it(record: Path) -> None:
    assert refs(record, "lane", "gate") == ["S-0001#2", "S-0001#1"]


def test_the_order_of_the_terms_asked_changes_nothing(record: Path) -> None:
    assert refs(record, "gate", "lane") == refs(record, "lane", "gate")


def test_two_terms_give_the_lines_one_term_through_does(record: Path) -> None:
    assert refs(record, "lane", "gate") == refs(record, "lane")


def test_a_term_gives_no_line_about_a_term_under_it(record: Path) -> None:
    assert "S-0001#3" not in refs(record, "lane", "gate")
