"""The terms a set of knowledge lines reaches: about, then up through is a and part of."""

from datetime import UTC, datetime

import pytest

from flowgraph.across.knowledge_list import KnowledgeEntry
from flowgraph.across.term_reach import TermReached, terms_reached
from flowgraph.term import Term

pytestmark = pytest.mark.view

ADDED = datetime(2026, 1, 1, tzinfo=UTC)
GATE = Term("gate", "a meaning", ADDED, (), ("lane",))
LANE = Term("lane", "a meaning", ADDED)
LANE_IS_A_PATH = Term("lane", "a meaning", ADDED, ("path",), ())
PATH = Term("path", "a meaning", ADDED)


def line(*about: str, ref: str = "S-0001#1") -> KnowledgeEntry:
    """A decision of S-0001 about those terms."""
    return KnowledgeEntry("S-0001", "decision", ADDED, "a text", about=list(about), ref=ref)


def test_a_line_about_a_term_reaches_it_then_what_it_is_part_of() -> None:
    held = {"gate": GATE, "lane": LANE}
    assert terms_reached([line("gate")], held) == [
        TermReached("gate", "about", "S-0001#1"),
        TermReached("lane", "part of", "gate"),
    ]


def test_the_walk_goes_on_through_is_a_to_any_depth() -> None:
    held = {"gate": GATE, "lane": LANE_IS_A_PATH, "path": PATH}
    assert terms_reached([line("gate")], held)[2] == TermReached("path", "is a", "lane")


def test_two_lines_about_one_term_list_it_once_from_the_first() -> None:
    entries = [line("gate"), line("gate", ref="S-0001#2")]
    assert terms_reached(entries, {"gate": Term("gate", "a meaning", ADDED)}) == [
        TermReached("gate", "about", "S-0001#1")
    ]


def test_a_term_reached_by_two_ways_is_listed_once_nearest() -> None:
    held = {"gate": GATE, "lane": LANE}
    assert terms_reached([line("gate", "lane")], held) == [
        TermReached("gate", "about", "S-0001#1"),
        TermReached("lane", "about", "S-0001#1"),
    ]


def test_a_cycle_ends_the_walk() -> None:
    held = {
        "gate": Term("gate", "a meaning", ADDED, (), ("lane",)),
        "lane": Term("lane", "a meaning", ADDED, (), ("gate",)),
    }
    assert terms_reached([line("gate")], held) == [
        TermReached("gate", "about", "S-0001#1"),
        TermReached("lane", "part of", "gate"),
    ]


def test_no_line_reaches_no_term() -> None:
    assert terms_reached([], {"gate": GATE}) == []


def test_a_line_about_no_term_reaches_none() -> None:
    assert terms_reached([line()], {"gate": GATE}) == []


def test_an_entry_with_no_ref_is_reached_from_its_item() -> None:
    assert terms_reached([line("gate", ref="")], {"gate": LANE}) == [
        TermReached("gate", "about", "S-0001")
    ]
