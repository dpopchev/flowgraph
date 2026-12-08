"""The mark of the knowledge list: the entries of one mark, and the line saying there are none."""

from datetime import UTC, datetime

import pytest

from flowgraph.across.knowledge_list import (
    KnowledgeEntry,
    chosen_mark,
    knowledge_text,
    newest_first,
)
from flowgraph.across.knowledge_unreached import unreached_entries
from flowgraph.knowledge.model import MarkError

pytestmark = pytest.mark.view

ON = datetime(2026, 1, 1, tzinfo=UTC)


def entry(ref: str, mark: str) -> KnowledgeEntry:
    return KnowledgeEntry("S-0001", "decision", ON, "a text", mark=mark, ref=ref)


ENTRIES = [entry("S-0001#1", "standing"), entry("S-0001#2", "open"), entry("S-0001#3", "")]


@pytest.mark.parametrize(("mark", "ref"), [("standing", "S-0001#1"), ("open", "S-0001#2")])
def test_newest_first_of_a_mark_keeps_the_entries_of_that_mark_alone(mark: str, ref: str) -> None:
    assert [e.ref for e in newest_first(ENTRIES, None, None, mark)] == [ref]


def test_newest_first_of_no_mark_keeps_every_entry() -> None:
    assert len(newest_first(ENTRIES, None, None, None)) == 3


@pytest.mark.parametrize("word", ["standing", "open"])
def test_chosen_mark_is_the_word_of_a_mark(word: str) -> None:
    assert chosen_mark(word) == word


def test_chosen_mark_of_none_is_none() -> None:
    assert chosen_mark(None) is None


def test_chosen_mark_refuses_a_word_that_is_no_mark() -> None:
    with pytest.raises(MarkError, match="no mark"):
        chosen_mark("bogus")


def test_knowledge_text_of_no_entry_names_the_mark_and_the_live_lines() -> None:
    expected = "no live standing knowledge lines in the record\n"
    assert knowledge_text([], None, None, None, True, "standing") == expected


def test_unreached_entries_hold_no_open_line() -> None:
    assert unreached_entries([entry("S-0001#2", "open")], frozenset()) == []
