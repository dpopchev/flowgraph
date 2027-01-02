"""The criterion of B-0274: the pages say a completed Feature takes its terms, as a work item."""

from pathlib import Path

import pytest

pytestmark = pytest.mark.functional

DOCS = Path(__file__).parents[2] / "docs"


def said(text: str) -> str:
    """The text with every run of white space as one space, so a wrapped sentence reads whole."""
    return " ".join(text.split())


@pytest.mark.parametrize(
    ("page", "words"),
    [
        (
            "reference.md",
            "of one in Backlog, of a completed work item and of a completed Feature",
        ),
        (
            "reference.md",
            "A completed Feature takes `--about` and `--external-name` alone, as a completed work "
            "item does",
        ),
        ("reference.md", "A completed Feature takes its terms the same way"),
        (
            "domain-model.md",
            "A completed Feature takes its terms and its external name alone, with no deviation",
        ),
    ],
    ids=["the-terms", "the-amend", "the-example", "the-model"],
)
def test_a_page_says_a_completed_feature_takes_its_terms(page: str, words: str) -> None:
    assert words in said((DOCS / page).read_text(encoding="utf-8"))
