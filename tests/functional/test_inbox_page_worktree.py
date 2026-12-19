"""The pages say which inbox a worktree of a work item lists: the notes of local/inbox in the
checkout of main, as fgraph status, a frame of fgraph watch and fgraph context each list them.

B-0240: the sentence about the inbox read in a worktree is checked in docs/reference.md and in
docs/domain-model.md, each read from its page with its line breaks as spaces.
"""

from pathlib import Path

import pytest

pytestmark = pytest.mark.functional

ROOT = Path(__file__).parents[2]
PAGES = [ROOT / "docs" / "reference.md", ROOT / "docs" / "domain-model.md"]
SENTENCE = (
    "In a worktree of a work item, `fgraph status`, a frame of `fgraph watch` and `fgraph context` "
    "each list the notes of local/inbox in the checkout of main."
)


@pytest.mark.parametrize("page", PAGES, ids=lambda page: page.name)
def test_the_page_says_which_inbox_a_worktree_lists(page: Path) -> None:
    assert SENTENCE in " ".join(page.read_text(encoding="utf-8").split())
