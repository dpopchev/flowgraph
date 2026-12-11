"""The criterion of S-0197: a day that `fgraph` prints in text is a day in UTC and says UTC.

Run end to end on a record in a temporary directory, through the file adapters of the package.
"""

from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

from tests.functional.command import fgraph

pytestmark = pytest.mark.functional

LATE_AT_MINUS_TWO = datetime(2026, 1, 1, 23, 30, tzinfo=timezone(timedelta(hours=-2)))
ADD_STORY = [
    *("add", "story", "a title"),
    *("--given", "a state", "--when", "an action", "--then", "another"),
]
NOTE = ["note", "S-0001", "--finding", "the file holds it"]
ADD_TERM = ["add", "term", "gate", "--means", "a check before a landing"]


def test_show_lists_the_day_in_utc(tmp_path: Path) -> None:
    fgraph(ADD_STORY, tmp_path)
    fgraph(NOTE, tmp_path)
    assert fgraph(["show", "S-0001"], tmp_path).out.endswith(
        "Tasks (0)\nKnowledge (1)\n  finding  2026-01-01 UTC  S-0001#1  the file holds it\n"
    )


def test_show_lists_the_day_in_utc_of_a_note_made_at_another_offset(tmp_path: Path) -> None:
    fgraph(ADD_STORY, tmp_path)
    fgraph(NOTE, tmp_path, now=lambda: LATE_AT_MINUS_TWO)
    assert fgraph(["show", "S-0001"], tmp_path).out.endswith(
        "  finding  2026-01-02 UTC  S-0001#1  the file holds it\n"
    )


def test_knowledge_lists_the_day_in_utc(tmp_path: Path) -> None:
    fgraph(ADD_STORY, tmp_path)
    fgraph(NOTE, tmp_path)
    assert fgraph(["knowledge"], tmp_path).out.startswith(
        "2026-01-01 UTC  finding  S-0001#1  the file holds it"
    )


def test_a_term_shows_the_day_added_in_utc(tmp_path: Path) -> None:
    fgraph(ADD_TERM, tmp_path)
    assert fgraph(["show", "gate"], tmp_path).out.endswith("  added  2026-01-01 UTC\n")
