"""The text of one knowledge line of an item: kind, day, ref and text, then mark, terms, files."""

from datetime import UTC, datetime

import pytest

from flowgraph.knowledge import KnowledgeRow, line_text

pytestmark = pytest.mark.view

NOW = datetime(2026, 1, 1, tzinfo=UTC)


def test_a_line_is_its_kind_day_ref_and_text() -> None:
    assert line_text("S-0001", 2, KnowledgeRow("finding", NOW, "a text")) == (
        "finding  2026-01-01 UTC  S-0001#2  a text"
    )


def test_the_mark_ends_the_text_before_the_terms_and_the_files() -> None:
    row = KnowledgeRow("decision", NOW, "a text", ["gate"], ["src/gate.py"], "standing")
    assert line_text("F-0001", 1, row) == (
        "decision  2026-01-01 UTC  F-0001#1  a text"
        "  (standing)  (about gate)  (governs src/gate.py)"
    )
