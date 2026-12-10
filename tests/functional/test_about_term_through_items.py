"""The criterion of S-0266: fgraph about TERM --through lists the work items the term reaches.

Run end to end through `run` on a record in a temporary directory: the work items not completed
that are about the term or whose Tasks name a file the lines about it govern.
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
    ["relate", "gate", "part-of", "lane"],
    ["add", "story", "the noting title", *CRITERION],
    [
        "note",
        "S-0001",
        "--decision",
        "the gate holds a state",
        "--about",
        "gate",
        "--governs",
        "src/gate.py",
    ],
    ["add", "story", "the backlog title", *CRITERION, "--about", "gate"],
    ["add", "story", "the upper title", *CRITERION, "--about", "lane"],
    ["add", "story", "the started title", *CRITERION],
    ["add", "task", "change the gate", "--parent", "S-0004", "--output", "changed: src/gate.py"],
    ["start", "S-0004"],
    ["add", "story", "the apart title", *CRITERION],
    ["add", "task", "change the lane", "--parent", "S-0005", "--output", "changed: src/lane.py"],
)
TEXT = "Work items\n  S-0002  backlog  the backlog title  (about gate)\n"


@pytest.fixture
def record(tmp_path: Path) -> Path:
    """Stories about the term, about the term above, naming the governed file, and apart."""
    for argv in RECORD:
        assert fgraph(argv, tmp_path).status == 0
    return tmp_path


def as_json(record: Path) -> dict[str, Any]:
    """The document `fgraph about gate --through --format json` prints."""
    return json.loads(fgraph(["about", "gate", "--through", "--format", "json"], record).out)


def test_the_text_lists_the_two_work_items_under_their_heading(record: Path) -> None:
    assert TEXT in fgraph(["about", "gate", "--through"], record).out


def test_the_json_lists_the_backlog_story_about_the_term_and_the_started_one_naming_the_file(
    record: Path,
) -> None:
    assert as_json(record)["items"] == [
        {"bucket": "backlog", "id": "S-0002", "title": "the backlog title", "via": "about gate"},
        {
            "bucket": "in-progress",
            "id": "S-0004",
            "title": "the started title",
            "via": "names src/gate.py",
        },
    ]
