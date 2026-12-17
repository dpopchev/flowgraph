"""The text of docs/guides/vocabulary-and-business-model.md, read alone; no process starts (S-0348).

The commands of the guide are run by tests/functional/test_guides.py, one test for every guide.
"""

import re
from pathlib import Path

import pytest

from tests.functional.page_commands import blocks, commands

pytestmark = pytest.mark.functional

GUIDE = Path(__file__).parents[2] / "docs" / "guides" / "vocabulary-and-business-model.md"
FENCE = "```"
ID = re.compile(r"\b[A-Z]-\d{4}\b")


def page() -> str:
    return GUIDE.read_text(encoding="utf-8") if GUIDE.is_file() else ""


def run_lines() -> list[str]:
    return [c.line for b in blocks(page()) if b.fence == "sh" for c in commands(b.lines)]


def above() -> str:
    """The text above the first command, on one line."""
    return " ".join(page().split(f"{FENCE}sh", 1)[0].split())


def test_the_guide_holds_its_commands() -> None:
    assert len(run_lines()) >= 40


def test_the_guide_ends_with_the_workflow_the_diagram_and_the_project_graph() -> None:
    assert run_lines()[-4:] == [
        "fgraph about coffee-order",
        "fgraph terms coffee-order --format mermaid",
        "fgraph graph --side project | head -9",
        "fgraph graph --side project | tail -9",
    ]


def test_the_guide_warns_that_an_older_fgraph_refuses_the_whole_record() -> None:
    assert "older than 0.66.0 refuses the whole record" in above()


def test_the_guide_shows_the_loop_of_the_workflow() -> None:
    assert "  check-drink  by barista  then hand-over  back to make-drink" in page()


def test_the_guide_shows_the_activity_done_by_no_actor() -> None:
    assert "hand-over  by no actor" in page()


def test_the_guide_has_the_reader_check_the_version() -> None:
    assert "fgraph --version" in run_lines()


def test_the_guide_shows_that_the_story_hands_over_the_term_and_its_meaning() -> None:
    assert "fgraph brief S-0001" in run_lines()


def test_the_use_case_tells_of_the_word_order_read_two_ways() -> None:
    assert "order" in above() and "reads it as" in above()


def test_the_guide_names_no_id_of_a_work_item_but_the_one_its_record_makes() -> None:
    assert set(ID.findall(page())) <= {"S-0001"}


def test_the_guide_says_a_term_named_gate_is_of_the_process_side() -> None:
    assert "`gate`" in page() and "process side" in page()


REPEATED = [
    "A term is of one of two sides",
    "A term you add is of the project side",
    "fgraph holds 22 such words",
    "A relation may close a loop",
    "Two names are read as written",
    "shown only because it touches a term",
]


def test_the_guide_repeats_none_of_the_five_sentences_read_twice() -> None:
    assert [phrase for phrase in REPEATED if phrase in page()] == []


def test_main_is_named_above_the_first_command_that_holds_it() -> None:
    assert "`main`" in above()


# each word of the page, and the sentence that says it where the word first stands
FIRST = {
    r"\bterm\b": "a term: a word of the project",
    r"\bworkflow\b": "a workflow: the steps of a business in order",
    r"\brelation\b": "a relation (a link between two terms)",
    r"\bcategory\b": "a category, which says what role a term plays",
}


@pytest.mark.parametrize("word", FIRST)
def test_each_word_is_said_where_it_first_stands(word: str) -> None:
    text = " ".join(page().split())
    first = re.search(word, text)
    said = FIRST[word]
    assert first is not None and said in text
    assert text.index(said) <= first.start() < text.index(said) + len(said)
