"""The reference says what fgraph brief and fgraph about of a file print for a superseded line.

B-0229: the sentence the reference gives the fgraph brief of a superseded line is checked here.

The sentence under `Governed by` in the section of fgraph brief is read from docs/reference.md:
fgraph brief leaves a line a later line supersedes out of Governed by, fgraph about of a file
leaves it out too, and fgraph knowledge lists every one.
"""

from pathlib import Path

import pytest

pytestmark = pytest.mark.functional

REFERENCE = Path(__file__).parents[2] / "docs" / "reference.md"
SECTION = "### fgraph brief\n"
SENTENCE = (
    "Under `Governed by` a line a later line supersedes is left out, as `fgraph about` of a file "
    "leaves it out; `fgraph knowledge` lists every one."
)


def brief_section() -> str:
    """The text of the section of fgraph brief in docs/reference.md, its line breaks as spaces."""
    text = REFERENCE.read_text(encoding="utf-8")
    return " ".join(text.split(SECTION, 1)[1].split("\n### ", 1)[0].split())


def test_the_brief_section_says_what_about_of_a_file_leaves_out() -> None:
    assert SENTENCE in brief_section()
