"""The links of the docs lead to a file and a heading that exist (S-0348, S-0349).

The reader of the links is page_links.py; the pages it reads are README.md, docs/reference.md,
docs/quickstart.md, docs/agents.md and each guide of docs/guides/, whole.
"""

from pathlib import Path

import pytest

from tests.functional.page_links import anchors, dead_links, leads_nowhere, links, slug
from tests.functional.test_readme import section

ROOT = Path(__file__).parents[2]
README = ROOT / "README.md"
GUIDES = sorted((ROOT / "docs" / "guides").glob("*.md"))
PAGES = [
    README,
    ROOT / "docs" / "reference.md",
    ROOT / "docs" / "quickstart.md",
    ROOT / "docs" / "agents.md",
    ROOT / "docs" / "lifecycle.md",
    *GUIDES,
]
PAGE = (
    "# Title\n\n## A heading, with `code`\n\n[one](other.md#a-heading) text\n\n"
    "```sh\n[two](gone.md)\n```\n"
)


@pytest.mark.view
def test_a_heading_is_slugged_as_the_host_anchors_it() -> None:
    assert slug("Terms, links, briefs and the tools of an agent") == (
        "terms-links-briefs-and-the-tools-of-an-agent"
    )


@pytest.mark.view
def test_a_link_in_a_fenced_block_is_not_read() -> None:
    assert links(PAGE) == ["other.md#a-heading"]


@pytest.mark.view
def test_the_anchors_of_a_page_are_those_of_its_headings() -> None:
    assert anchors(PAGE) == ["title", "a-heading-with-code"]


@pytest.mark.view
def test_a_link_to_a_missing_file_leads_nowhere(tmp_path: Path) -> None:
    page = tmp_path / "page.md"
    assert leads_nowhere(page, "[x](gone.md)") == ["gone.md"]


@pytest.mark.view
def test_a_link_to_a_missing_heading_leads_nowhere(tmp_path: Path) -> None:
    (tmp_path / "other.md").write_text("# One\n", encoding="utf-8")
    assert leads_nowhere(tmp_path / "page.md", "[x](other.md#two)") == ["other.md#two"]


@pytest.mark.view
def test_a_link_to_an_existing_file_and_heading_leads_somewhere(tmp_path: Path) -> None:
    (tmp_path / "other.md").write_text("# One\n", encoding="utf-8")
    assert leads_nowhere(tmp_path / "page.md", "[x](other.md#one)") == []


@pytest.mark.view
def test_a_link_to_a_host_is_not_read(tmp_path: Path) -> None:
    assert leads_nowhere(tmp_path / "page.md", "[x](https://example.com/gone)") == []


@pytest.mark.view
def test_a_heading_that_stands_twice_is_anchored_with_the_number_a_host_adds() -> None:
    assert anchors("# One\n\n## Two\n\n## One\n\n## One\n") == ["one", "two", "one-1", "one-2"]


@pytest.mark.view
def test_a_link_to_the_second_of_two_equal_headings_leads_somewhere(tmp_path: Path) -> None:
    (tmp_path / "other.md").write_text("# One\n\n# One\n", encoding="utf-8")
    assert leads_nowhere(tmp_path / "page.md", "[x](other.md#one-1)") == []


@pytest.mark.view
def test_a_dead_link_is_refused_naming_the_page_and_the_link(tmp_path: Path) -> None:
    page = tmp_path / "page.md"
    page.write_text("[x](gone.md) and [y](https://example.com/gone)\n", encoding="utf-8")
    assert dead_links(page) == [f"{page}: gone.md"]


@pytest.mark.functional
def test_the_features_of_the_readme_hold_links() -> None:
    assert len(links(section(README.read_text(encoding="utf-8"), "Features"))) == 6


@pytest.mark.functional
@pytest.mark.parametrize("page", PAGES, ids=lambda path: path.name)
def test_each_link_of_a_page_leads_to_a_file_and_a_heading(page: Path) -> None:
    assert dead_links(page) == []


@pytest.mark.functional
def test_docs_guides_holds_a_guide() -> None:
    assert GUIDES != []
