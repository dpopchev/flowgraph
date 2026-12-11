"""The steps of B-0145: several ids through list a line of no mark as one term through does.

Run end to end through `run` on a record in a temporary directory, with no git in the record.
"""

import json
from pathlib import Path
from typing import Any

import pytest

from tests.functional.command import fgraph

pytestmark = pytest.mark.functional

CRITERION = ("--given", "g", "--when", "w", "--then", "t")
RECORD = (
    ["add", "term", "lane", "--means", "a line of work"],
    ["add", "term", "gate", "--means", "a check before a landing"],
    ["add", "story", "A", *CRITERION, "--complexity", "low", "--about", "lane"],
    ["note", "S-0001", "--decision", "Lane lines open.", "--about", "lane"],
)
THROUGH = ["about", "--through", "--format", "json"]


@pytest.fixture
def record(tmp_path: Path) -> Path:
    """A record whose one line of no mark is about lane."""
    for argv in RECORD:
        assert fgraph(argv, tmp_path).status == 0
    return tmp_path


def refs(record: Path, *ids: str) -> list[str]:
    """The refs of the lines the JSON of the ids lists, in order."""
    document: dict[str, Any] = json.loads(fgraph([*THROUGH, *ids], record).out)
    return [part["ref"] for part in document["governed_by"]]


def test_a_term_lists_the_line_of_no_mark(record: Path) -> None:
    assert refs(record, "lane") == ["S-0001#1"]


def test_several_terms_list_the_line_of_no_mark(record: Path) -> None:
    assert refs(record, "lane", "gate") == ["S-0001#1"]


def test_the_terms_of_several_list_the_line_of_no_mark_the_same_way(record: Path) -> None:
    assert refs(record, "gate", "lane") == refs(record, "lane")
