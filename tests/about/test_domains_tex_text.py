"""The block of a folder of text files in the listing of fgraph about TERM --domains (S-0396)."""

import json

import pytest

from flowgraph.about.domains import Domain, Home
from flowgraph.about.domains_text import FIRST, domains_json, domains_text
from flowgraph.about.model import ModelField, ModelType
from flowgraph.about.modelled import ModelFile

pytestmark = pytest.mark.view


def folder(headings: tuple[str, ...], labels: tuple[str, ...], code: bool = False) -> Domain:
    """A domain chapters/10_search whose one home is a folder of text files."""
    return Domain(
        "chapters/10_search",
        (Home("chapters/10_search/", (), (), (), headings, labels, True, code),),
    )


def test_a_text_folder_lists_its_headings_then_its_labels_and_no_states() -> None:
    text = domains_text("search", "the walk", [folder(("Search", "Walk"), ("ch:search",))])
    assert text == (
        "search\n"
        "  means  the walk\n"
        "  domains (1)\n"
        "    chapters/10_search\n"
        "      home  chapters/10_search/\n"
        "        headings\n"
        "          Search\n"
        "          Walk\n"
        "        labels\n"
        "          ch:search\n"
    )


def test_more_than_ten_headings_or_labels_show_the_first_ten_and_the_count_of_the_rest() -> None:
    names = tuple(f"n{index:02d}" for index in range(FIRST + 3))
    text = domains_text("search", "the walk", [folder(names, names[:FIRST])])
    assert "          n09\n          3 more headings\n" in text
    assert "n10\n          n11" not in text
    assert "more labels" not in text


def test_a_text_folder_with_no_heading_and_no_label_says_so() -> None:
    assert "        no heading and no label\n" in domains_text("search", "m", [folder((), ())])


def test_a_folder_with_text_and_python_shows_both_reads() -> None:
    made = ModelType("Search", (), (ModelField("query", "str"),))
    home = Home(
        "lib/search/",
        (ModelFile("lib/search/search.py", (made,)),),
        headings=("Search",),
        text=True,
    )
    text = domains_text("search", "m", [Domain("lib/search", (home,))])
    assert text.endswith(
        "      home  lib/search/\n"
        "        headings\n"
        "          Search\n"
        "        Search  lib/search/search.py\n"
        "          query: str\n"
    )


def test_the_json_gives_the_first_ten_headings_and_labels_with_the_count_of_the_rest() -> None:
    names = tuple(f"n{index:02d}" for index in range(FIRST + 2))
    home = json.loads(domains_json("search", "m", [folder(names, ("a",))]))["domains"][0]["homes"][
        0
    ]
    assert (home["headings"], home["headings_folded"], home["labels"], home["labels_folded"]) == (
        list(names[:FIRST]),
        2,
        ["a"],
        0,
    )
