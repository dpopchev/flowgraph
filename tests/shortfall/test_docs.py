"""The docs that no live standing line governs: the pure reader, with fake lines and docs."""

from datetime import UTC, datetime

import pytest

from flowgraph.across.knowledge_list import KnowledgeEntry
from flowgraph.shortfall.docs import Doc, docs_no_standing_line
from flowgraph.shortfall.model import Finding

NOTED = datetime(2026, 12, 1, tzinfo=UTC)


def entry(ref: str, governs: list[str]) -> KnowledgeEntry:
    """A standing decision of the item S-0001 under that ref, governing the paths given."""
    return KnowledgeEntry("S-0001", "decision", NOTED, "a rule", [], governs, "standing", ref)


@pytest.mark.view
def test_a_doc_no_standing_line_governs_is_a_finding_by_its_path() -> None:
    assert docs_no_standing_line([], [Doc("docs/guide.md", "Guide")]) == [
        Finding("docs/guide.md", None, "Guide")
    ]


@pytest.mark.view
def test_a_doc_a_standing_line_governs_is_no_finding() -> None:
    found = docs_no_standing_line(
        [entry("S-0001#1", ["docs/guide.md"])], [Doc("docs/guide.md", "Guide")]
    )
    assert found == []


@pytest.mark.view
def test_a_doc_under_a_folder_a_standing_line_governs_is_no_finding() -> None:
    found = docs_no_standing_line([entry("S-0001#1", ["docs/"])], [Doc("docs/a/b.md", "B")])
    assert found == []


@pytest.mark.view
def test_a_folder_named_as_a_prefix_of_another_governs_nothing_under_it() -> None:
    found = docs_no_standing_line([entry("S-0001#1", ["docs"])], [Doc("docsx/a.md", "A")])
    assert found == [Finding("docsx/a.md", None, "A")]


@pytest.mark.view
def test_a_doc_with_no_heading_is_a_finding_with_an_empty_title() -> None:
    assert docs_no_standing_line([], [Doc("README.md", "")]) == [Finding("README.md", None, "")]


@pytest.mark.view
def test_the_findings_are_in_path_order_whatever_the_order_of_the_docs_listed() -> None:
    found = docs_no_standing_line([], [Doc("docs/a.md", "A"), Doc("README.md", "R")])
    assert [each.subject for each in found] == ["README.md", "docs/a.md"]
