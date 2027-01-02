"""The domain model says a release of a main already tagged is refused, by the name of its tag.

U-0161: the sentence is checked in docs/domain-model.md, read from the page with its line breaks
as spaces.
"""

from pathlib import Path

import pytest

pytestmark = pytest.mark.functional

ROOT = Path(__file__).parents[2]
PAGE = ROOT / "docs" / "domain-model.md"
SENTENCE = (
    "A release of a main whose newest commit holds the last tag, with nothing completed since it, "
    "is refused as already released: the line is `main is already released as v0.1.0: nothing "
    "is completed since`."
)


def test_the_page_says_a_release_of_a_main_already_tagged_is_refused() -> None:
    assert SENTENCE in " ".join(PAGE.read_text(encoding="utf-8").split())
