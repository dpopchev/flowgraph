"""The links of README.md and of the guides lead to a file and a heading that exist (S-0348).

The reader of the links is page_links.py; the pages it reads are the section Features of
README.md and each guide of docs/guides/.
"""

from pathlib import Path

import pytest

from tests.functional.page_links import anchors, leads_nowhere, links, slug
from tests.functional.test_readme import section

ROOT = Path(__file__).parents[2]
README = ROOT / "README.md"
GUIDES = sorted((ROOT / "docs" / "guides").glob("*.md"))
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


@pytest.mark.functional
def test_each_link_of_the_features_of_the_readme_leads_to_a_file_and_a_heading() -> None:
    text = README.read_text(encoding="utf-8")
    assert leads_nowhere(README, section(text, "Features")) == []


@pytest.mark.functional
def test_the_features_of_the_readme_hold_links() -> None:
    assert len(links(section(README.read_text(encoding="utf-8"), "Features"))) == 6


@pytest.mark.functional
@pytest.mark.parametrize("guide", GUIDES, ids=lambda path: path.name)
def test_each_link_of_a_guide_leads_to_a_file_and_a_heading(guide: Path) -> None:
    assert leads_nowhere(guide, guide.read_text(encoding="utf-8")) == []


@pytest.mark.functional
def test_docs_guides_holds_a_guide() -> None:
    assert GUIDES != []
