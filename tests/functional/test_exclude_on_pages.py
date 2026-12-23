"""The pages that tell the two commands name the key about.exclude, each by its own sentence, and
the lines the program prints for a path of it (S-0402)."""

from pathlib import Path

import pytest

pytestmark = pytest.mark.functional

DOCS = Path(__file__).parents[2] / "docs"
SENTENCES = {
    "reference.md": "The key `about.exclude` leaves paths out",
    "domain-model.md": "the files under a path of about.exclude",
    "agents.md": "leaving out the files under the paths of `about.exclude`",
    "guides/vocabulary-and-business-model.md": 'about.exclude "lib/shop/plumbing"',
    "guides/in-sync-with-the-code.md": "`fgraph config set about.exclude src/shop/helpers`",
}
HELD = {
    "reference.md": "The tools config_set and config_unset of fgraph mcp refuse the key as the "
    "developer's to set and to clear",
    "domain-model.md": "the tools of fgraph mcp refuse it as the developer's to set and to clear",
    "agents.md": "refuse as the developer's to set and to clear",
}
LINES = {
    "the note": "src/shop/helpers names no file or folder yet: it is left out once it is there",
    "the deep path": 'about.exclude is "nowhere/deep": nowhere/deep is no file or folder of the '
    "repository, and neither is the folder it would be in",
    "the outside path": 'about.exclude is "../x": ../x is no file or folder of the repository',
}


def words(page: str) -> str:
    """The text of the page with its line breaks folded into one space."""
    return " ".join((DOCS / page).read_text(encoding="utf-8").split())


@pytest.mark.parametrize("page", SENTENCES)
def test_the_page_tells_the_key_that_leaves_a_path_out(page: str) -> None:
    assert SENTENCES[page] in words(page)


@pytest.mark.parametrize("page", HELD)
def test_the_page_tells_the_tools_refuse_the_key_to_set_and_to_clear(page: str) -> None:
    assert HELD[page] in words(page)


@pytest.mark.parametrize("line", LINES)
def test_the_reference_tells_the_line_the_program_prints(line: str) -> None:
    assert LINES[line] in words("reference.md")
