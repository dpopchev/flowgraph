"""The line of a standing line in the context: its ref, files, terms and its text cut short."""

from datetime import datetime

import pytest

from flowgraph.across.knowledge_list import KnowledgeEntry
from flowgraph.context.read import standing_line

pytestmark = pytest.mark.view

NOTED = datetime(2026, 12, 8, 9, 0)


def entry(
    text: str = "a short text",
    governs: list[str] | None = None,
    about: list[str] | None = None,
) -> KnowledgeEntry:
    return KnowledgeEntry(
        "S-0001",
        "decision",
        NOTED,
        text,
        about or [],
        governs or [],
        "standing",
        "S-0001#1",
    )


def test_the_line_holds_the_ref_the_files_the_terms_and_the_text() -> None:
    assert standing_line(entry(governs=["a.py", "b.py"], about=["agent", "brief"])) == (
        "S-0001#1  a.py, b.py  agent, brief  a short text\n"
    )


def test_a_line_that_governs_no_file_says_no_file() -> None:
    assert standing_line(entry(about=["agent"])) == "S-0001#1  no file  agent  a short text\n"


def test_a_line_about_no_term_says_no_term() -> None:
    assert standing_line(entry(governs=["a.py"])) == "S-0001#1  a.py  no term  a short text\n"


def test_two_sentences_give_the_first() -> None:
    assert standing_line(entry(text="It rules a file. It was decided.")) == (
        "S-0001#1  no file  no term  It rules a file.\n"
    )


def test_a_first_sentence_of_250_characters_is_cut_to_200_with_its_three_dots() -> None:
    assert standing_line(entry(text="x" * 250 + ". Next.")) == (
        "S-0001#1  no file  no term  " + "x" * 197 + "...\n"
    )


def test_a_sentence_of_150_characters_is_whole() -> None:
    assert standing_line(entry(text="z" * 150)) == "S-0001#1  no file  no term  " + "z" * 150 + "\n"


def test_a_text_of_exactly_100_characters_is_kept_whole() -> None:
    text = "y" * 100
    assert standing_line(entry(text=text)) == "S-0001#1  no file  no term  " + text + "\n"


def test_a_newline_in_the_text_is_turned_into_a_space() -> None:
    assert standing_line(entry(text="one\ntwo")) == "S-0001#1  no file  no term  one two\n"
