"""The criterion of S-0315: fgraph knowledge --unplaced lists the lines placed on no side.

Run end to end through `run` on the files of a record in a temporary directory; no git is opened.
"""

import json
from pathlib import Path

import pytest

from tests.functional.command import fgraph

pytestmark = pytest.mark.functional

ADD_STORY = ["add", "story", "a title", "--given", "a", "--when", "b", "--then", "c"]
ADD_TASK = ["add", "task", "a task title", "--parent", "S-0001", "--output", "an output"]
RECORD = (
    ADD_STORY,
    ADD_TASK,
    ["start", "S-0001"],
    ["start", "T-0001"],
    ["note", "S-0001", "--finding", "the queue is one file", "--side", "project"],
    ["note", "S-0001", "--finding", "the lane lists its tasks", "--side", "process"],
    ["note", "S-0001", "--finding", "the line has no side"],
)
FIRST = "the queue is one file"
SECOND = "the lane lists its tasks"
THIRD = "the line has no side"
EMPTY = "no unplaced knowledge lines in the record\n"


@pytest.fixture
def record(tmp_path: Path) -> Path:
    """A record whose S-0001 holds a line of the project, one of the process and one of none."""
    for argv in RECORD:
        outcome = fgraph(argv, tmp_path)
        assert outcome.status == 0, outcome.err
    return tmp_path


@pytest.mark.xfail(strict=True)
def test_unplaced_lists_the_line_with_no_side_and_neither_other(record: Path) -> None:
    out = fgraph(["knowledge", "--unplaced"], record).out
    assert (THIRD in out, FIRST in out, SECOND in out) == (True, False, False)


@pytest.mark.xfail(strict=True)
def test_unplaced_json_holds_that_one_line_with_its_side_null(record: Path) -> None:
    lines = json.loads(fgraph(["knowledge", "--unplaced", "--format", "json"], record).out)
    assert [(line["text"], line["side"]) for line in lines["lines"]] == [(THIRD, None)]


@pytest.mark.xfail(strict=True)
def test_unplaced_with_side_is_refused_with_exit_2_naming_both_options(record: Path) -> None:
    outcome = fgraph(["knowledge", "--unplaced", "--side", "project"], record)
    last = outcome.err.splitlines()[-1]
    assert (outcome.status, "--unplaced" in last, "--side" in last) == (2, True, True)


def test_unplaced_with_side_lists_nothing(record: Path) -> None:
    assert fgraph(["knowledge", "--unplaced", "--side", "project"], record).out == ""


@pytest.mark.xfail(strict=True)
def test_once_placed_unplaced_lists_no_line_and_says_so(record: Path) -> None:
    placed = fgraph(["place", "S-0001#3", "--side", "project"], record)
    outcome = fgraph(["knowledge", "--unplaced"], record)
    assert (placed.status, outcome.status, outcome.out) == (0, 0, EMPTY)


def test_knowledge_with_no_option_still_lists_the_line_with_no_side(record: Path) -> None:
    assert THIRD in fgraph(["knowledge"], record).out
