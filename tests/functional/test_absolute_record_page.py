"""The pages say what a start does under a key git config fgraph.record that is absolute.

B-0266: the sentence is checked in docs/reference.md and in docs/domain-model.md, each read from
its page with its line breaks as spaces.
"""

from pathlib import Path

import pytest

pytestmark = pytest.mark.functional

ROOT = Path(__file__).parents[2]
PAGES = [ROOT / "docs" / "reference.md", ROOT / "docs" / "domain-model.md"]
SENTENCE = (
    "With the development on, `fgraph start` of a work item or a Feature exits 2 and writes "
    "nothing when the key holds an absolute path, since the worktree of a started work item "
    "would read the record of main: name a path relative to the root of the repository."
)


@pytest.mark.parametrize("page", PAGES, ids=lambda page: page.name)
def test_the_page_says_a_start_is_refused_under_an_absolute_key(page: Path) -> None:
    assert SENTENCE in " ".join(page.read_text(encoding="utf-8").split())
