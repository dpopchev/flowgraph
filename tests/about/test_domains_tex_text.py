"""The block of a folder of text files in the listing of fgraph about TERM --domains (S-0396)."""

import json

import pytest

from flowgraph.about.domains import Domain, Home
from flowgraph.about.domains_text import FIRST, domains_json, domains_text
from flowgraph.about.model import ModelField, ModelType
from flowgraph.about.modelled import ModelFile

pytestmark = pytest.mark.view


def folder(headings: tuple[str, ...], labels: tuple[str, ...], code: bool = False) -> Domain:
    """A domain handbook/10_order whose one home is a folder of text files."""
    return Domain(
        "handbook/10_order",
        (Home("handbook/10_order/", (), (), (), headings, labels, True, code),),
    )


def test_a_text_folder_lists_its_headings_then_its_labels_and_no_states() -> None:
    text = domains_text(
        "order", "what a customer asks for", [folder(("Order", "Invoice"), ("sec:order",))]
    )
    assert text == (
        "order\n"
        "  means  what a customer asks for\n"
        "  domains (1)\n"
        "    handbook/10_order\n"
        "      home  handbook/10_order/\n"
        "        headings\n"
        "          Order\n"
        "          Invoice\n"
        "        labels\n"
        "          sec:order\n"
    )


def test_more_than_ten_headings_or_labels_show_the_first_ten_and_the_count_of_the_rest() -> None:
    names = tuple(f"n{index:02d}" for index in range(FIRST + 3))
    text = domains_text("order", "what a customer asks for", [folder(names, names[:FIRST])])
    assert "          n09\n          3 more headings\n" in text
    assert "n10\n          n11" not in text
    assert "more labels" not in text


def test_a_text_folder_with_no_heading_and_no_label_says_so() -> None:
    assert "        no heading and no label\n" in domains_text("order", "m", [folder((), ())])


def test_a_folder_with_text_and_python_shows_both_reads() -> None:
    made = ModelType("Order", (), (ModelField("id", "str"),))
    home = Home(
        "lib/order/",
        (ModelFile("lib/order/order.py", (made,)),),
        headings=("Order",),
        text=True,
    )
    text = domains_text("order", "m", [Domain("lib/order", (home,))])
    assert text.endswith(
        "      home  lib/order/\n"
        "        headings\n"
        "          Order\n"
        "        Order  lib/order/order.py\n"
        "          id: str\n"
    )


def test_the_json_gives_the_first_ten_headings_and_labels_with_the_count_of_the_rest() -> None:
    names = tuple(f"n{index:02d}" for index in range(FIRST + 2))
    home = json.loads(domains_json("order", "m", [folder(names, ("a",))]))["domains"][0]["homes"][0]
    assert (home["headings"], home["headings_folded"], home["labels"], home["labels_folded"]) == (
        list(names[:FIRST]),
        2,
        ["a"],
        0,
    )
