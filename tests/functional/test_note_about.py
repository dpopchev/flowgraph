"""The criterion of S-0072: a line noted about a term is listed by the show of term and item.

Run end to end on a record in a temporary directory, through the file adapters of the package.
"""

from pathlib import Path

import pytest

from tests.functional.command import Outcome, fgraph

pytestmark = pytest.mark.functional

ADD_STORY = [
    *("add", "story", "a title"),
    *("--given", "a state", "--when", "an action", "--then", "another"),
]
NOTE = ["note", "S-0001", "--decision", "a gate runs on main", "--about", "gate"]


@pytest.fixture
def noted(tmp_path: Path) -> Outcome:
    """The note of a decision about the term gate, on a record with that term and a Story."""
    fgraph(["add", "term", "gate", "--means", "a check before a landing"], tmp_path)
    fgraph(ADD_STORY, tmp_path)
    return fgraph(NOTE, tmp_path)


def test_note_about_a_term_exits_with_zero(noted: Outcome) -> None:
    assert noted.status == 0


def test_show_of_the_term_lists_the_line_with_the_id_of_the_story(
    noted: Outcome, tmp_path: Path
) -> None:
    shown = fgraph(["show", "gate"], tmp_path).out
    assert "    S-0001  decision  2026-01-01 UTC  a gate runs on main\n" in shown


def test_show_of_the_story_lists_the_term(noted: Outcome, tmp_path: Path) -> None:
    assert "(about gate)" in fgraph(["show", "S-0001"], tmp_path).out
