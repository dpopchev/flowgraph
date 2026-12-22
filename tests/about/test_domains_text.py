"""The listing of fgraph about TERM --domains, as text and as JSON."""

import json

import pytest

from flowgraph.about.domains import Domain, Home
from flowgraph.about.domains_text import FIRST, domains_json, domains_text
from flowgraph.about.model import ModelField, ModelMember, ModelType
from flowgraph.about.modelled import ModelFile

pytestmark = pytest.mark.view

MEANING = "what a customer buys"


def domain(name: str, fields: tuple[str, ...] = ("total",)) -> Domain:
    """A domain src/NAME with the file home order.py and a class Order with those fields."""
    path = f"src/{name}/order.py"
    made = ModelType("Order", (), tuple(ModelField(each, "int") for each in fields))
    return Domain(f"src/{name}", (Home(path, (ModelFile(path, (made,)),)),))


def test_the_text_opens_with_the_term_and_its_meaning_then_a_block_a_domain() -> None:
    text = domains_text("order", MEANING, [domain("billing", ("total", "paid")), domain("ship")])
    assert text == (
        "order\n"
        "  means  what a customer buys\n"
        "  domains (2)\n"
        "    src/billing\n"
        "      home  src/billing/order.py\n"
        "        Order\n"
        "          total: int\n"
        "          paid: int\n"
        "    src/ship\n"
        "      home  src/ship/order.py\n"
        "        Order\n"
        "          total: int\n"
    )


def test_a_class_read_in_a_file_of_a_folder_home_names_that_file() -> None:
    made = ModelType("Order", ("Base",), ())
    home = Home("src/shop/order/", (ModelFile("src/shop/order/lines.py", (made,)),))
    text = domains_text("order", MEANING, [Domain("src/shop/order", (home,))])
    assert "        Order(Base)  src/shop/order/lines.py\n" in text


def test_the_members_of_an_enum_class_are_listed_in_place_of_fields() -> None:
    made = ModelType(
        "Order", ("Enum",), (), (ModelMember("NEW", "'new'"), ModelMember("OLD", None))
    )
    home = Home("src/shop/order.py", (ModelFile("src/shop/order.py", (made,)),))
    text = domains_text("order", MEANING, [Domain("src/shop", (home,))])
    assert text.endswith("          NEW = 'new'\n          OLD\n")


def test_a_home_with_no_class_named_after_the_term_says_so() -> None:
    home = Home("src/shop/order.py", ())
    text = domains_text("order", MEANING, [Domain("src/shop", (home,))])
    assert text.endswith("      home  src/shop/order.py\n        no class named order\n")


def test_past_ten_domains_the_first_ten_are_listed_and_the_rest_folded_to_a_count() -> None:
    names = [f"d{place:02}" for place in range(FIRST + 3)]
    text = domains_text("order", MEANING, [domain(name) for name in names])
    listed = [name for name in names if f"    src/{name}\n" in text]
    assert (listed, text.endswith("    3 more domains\n"), "domains (13)" in text) == (
        names[:FIRST],
        True,
        True,
    )


def test_ten_domains_are_not_folded() -> None:
    text = domains_text("order", MEANING, [domain(f"d{place:02}") for place in range(FIRST)])
    assert "more domains" not in text


def test_a_term_with_no_home_is_one_line_that_says_so() -> None:
    assert domains_text("invoice", MEANING, []) == (
        "no domain of src/ holds a home of the term invoice\n"
    )


def test_the_json_holds_the_count_the_first_ten_domains_and_the_folded_count() -> None:
    document = json.loads(
        domains_json("order", MEANING, [domain(f"d{place:02}") for place in range(FIRST + 2)])
    )
    assert (document["count"], document["folded"], len(document["domains"])) == (12, 2, FIRST)


def test_the_json_of_a_domain_holds_its_path_its_home_and_the_fields_in_order() -> None:
    document = json.loads(domains_json("order", MEANING, [domain("billing", ("total", "paid"))]))
    made = document["domains"][0]["homes"][0]["types"][0]
    assert (
        document["domains"][0]["path"],
        made["name"],
        [one["name"] for one in made["fields"]],
    ) == (
        "src/billing",
        "Order",
        ["total", "paid"],
    )
