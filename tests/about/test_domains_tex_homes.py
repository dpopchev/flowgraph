"""A folder of text files named after a term is a domain of it, with its headings and labels."""

import pytest

from flowgraph.about.domains import homes_of
from flowgraph.about.domains_role import listing_of

pytestmark = pytest.mark.view

CHAPTER = "\\chapter{Search}\\label{ch:search}\n"
PYTHON = "class Search:\n    query: str\n"


def test_the_outermost_folder_named_after_the_term_is_the_one_domain_with_its_files_read() -> None:
    texts = {
        "chapters/10_search/intro.tex": CHAPTER,
        "chapters/10_search/figures/search/one.tex": "\\label{fig:one}\n",
        "chapters/10_search/figures/one.png": "",
    }
    found = homes_of("search", texts)
    assert [each.path for each in found] == ["chapters/10_search"]
    home = found[0].homes[0]
    assert (home.path, home.text, home.code) == ("chapters/10_search/", True, False)
    assert (home.headings, home.labels) == (("Search",), ("fig:one", "ch:search"))


def test_a_folder_of_images_alone_is_no_domain() -> None:
    assert homes_of("search", {"chapters/10_search/one.png": ""}) == []


def test_a_text_file_outside_a_folder_named_after_the_term_is_no_home() -> None:
    assert homes_of("search", {"chapters/search.tex": CHAPTER}) == []


def test_a_name_that_starts_with_an_underscore_or_a_dot_is_skipped() -> None:
    texts = {"chapters/10_search/_draft.tex": CHAPTER, "chapters/10_search/.old/a.tex": CHAPTER}
    assert homes_of("search", texts) == []


def test_a_folder_with_text_and_python_is_one_home_that_holds_both_reads() -> None:
    texts = {"lib/search/a.tex": CHAPTER, "lib/search/search.py": PYTHON}
    found = homes_of("search", texts)
    assert [each.path for each in found] == ["lib/search"]
    home = found[0].homes[0]
    assert (home.text, home.code, home.headings, len(home.files)) == (True, True, ("Search",), 1)


def test_a_folder_of_python_alone_holds_no_text() -> None:
    home = homes_of("search", {"lib/search/search.py": PYTHON})[0].homes[0]
    assert (home.text, home.code, home.headings, home.labels) == (False, True, (), ())


def test_a_domain_of_text_alone_is_kept_by_the_role_rule() -> None:
    texts = {
        "chapters/10_search/a.tex": CHAPTER,
        "lib/pkg/search.py": PYTHON,
        "lib/pkg/other.py": "x = 1\n",
    }
    listed = listing_of("search", texts)
    assert (sorted(each.path for each in listed.domains), listed.role) == (
        ["chapters/10_search", "lib/pkg/search.py"],
        None,
    )
