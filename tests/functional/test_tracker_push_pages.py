"""The pages under docs say who pushes the record to the tracker: each names the tool tracker_push
with the key tracker.approver (S-0404)."""

import re
from pathlib import Path

import pytest

pytestmark = pytest.mark.functional

DOCS = Path(__file__).parents[2] / "docs"
PAGES = ["reference.md", "domain-model.md", "guides/teams-and-releases.md"]


@pytest.mark.parametrize("page", PAGES)
def test_a_page_names_the_tool_tracker_push_with_its_key(page: str) -> None:
    paragraphs = re.split(r"\n\s*\n|\n(?=- )", (DOCS / page).read_text(encoding="utf-8"))
    assert any("tracker_push" in text and "tracker.approver" in text for text in paragraphs)
