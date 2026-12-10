"""The standing lines that govern no file and are about no term: the entries kept, and the kind."""

from datetime import UTC, datetime

import pytest

from flowgraph.across.knowledge_list import KnowledgeEntry
from flowgraph.shortfall.lines import bare_entries
from flowgraph.shortfall.model import Kind

pytestmark = pytest.mark.view

NOTED = datetime(2026, 12, 1, tzinfo=UTC)


def entry(
    ref: str, about: list[str] | None = None, governs: list[str] | None = None
) -> KnowledgeEntry:
    """A standing decision of the item S-0001 under that ref, about and governing what is given."""
    return KnowledgeEntry(
        "S-0001", "decision", NOTED, "a rule", about or [], governs or [], "standing", ref
    )


def test_an_entry_about_no_term_and_governing_no_file_is_kept() -> None:
    assert bare_entries([entry("S-0001#1")]) == [entry("S-0001#1")]


def test_an_entry_governing_a_file_is_left_out() -> None:
    assert bare_entries([entry("S-0001#1", governs=["src/gate.py"])]) == []


def test_an_entry_about_a_term_is_left_out() -> None:
    assert bare_entries([entry("S-0001#1", about=["gate"])]) == []


def test_the_entries_are_kept_in_the_order_given() -> None:
    entries = [entry("S-0002#1"), entry("S-0001#1"), entry("S-0003#2")]
    assert [each.ref for each in bare_entries(entries)] == ["S-0002#1", "S-0001#1", "S-0003#2"]


def test_the_kind_is_named_by_its_word() -> None:
    assert str(Kind.STANDING_LINE_BARE) == "standing-line-no-file-no-term"
