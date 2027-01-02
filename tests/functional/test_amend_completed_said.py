"""The criterion of B-0268: the help and the pages say a completed work item takes its terms."""

from pathlib import Path

import pytest

from flowgraph.mcp.stdio import SERVED
from flowgraph.mcp.tools import tool_listed
from tests.functional.command import fgraph

pytestmark = pytest.mark.functional

DOCS = Path(__file__).parents[2] / "docs"


def said(text: str) -> str:
    """The text with every run of white space as one space, so a wrapped sentence reads whole."""
    return " ".join(text.split())


def test_the_help_of_about_names_the_parts_a_completed_work_item_takes() -> None:
    helped = fgraph(["amend", "--help"], Path("/work"), record=False, is_dir=lambda _: False)
    assert "with --external-name, the parts a completed work item takes" in said(helped.out)


def test_the_tool_amend_says_it_rewrites_the_terms_of_a_completed_work_item() -> None:
    (amend,) = [tool_listed(tool) for tool in SERVED if tool.name == "amend"]
    assert "the terms of a completed work item" in amend["description"]


@pytest.mark.parametrize(
    ("page", "words"),
    [
        (
            "reference.md",
            "`fgraph amend` of one in Backlog, of a completed work item and of a completed "
            "Feature take it",
        ),
        ("reference.md", "A completed work item takes `--about` and `--external-name` alone"),
        ("reference.md", "fgraph amend S-0001 --about gate # amended S-0001"),
        ("domain-model.md", "a completed one takes its terms and its external name alone"),
        ("agents.md", "the terms of a completed work item"),
    ],
    ids=["the-terms", "the-amend", "the-example", "the-model", "the-agents"],
)
def test_a_page_says_a_completed_work_item_takes_its_terms(page: str, words: str) -> None:
    assert words in said((DOCS / page).read_text(encoding="utf-8"))
