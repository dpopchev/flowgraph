"""The lines of the actions that relate a term to another, as text and as JSON."""

import json

import pytest

from flowgraph.about.domains_fields import Held
from flowgraph.about.domains_moves import Action
from flowgraph.about.domains_relations import Link, Relating, Relation
from flowgraph.about.domains_relations_text import relation_json, relation_text

pytestmark = pytest.mark.view

PATH = "src/invoice/invoice.py"


def holding(name: str = "invoice", annotation: str = "InvoiceId") -> Held:
    """A field of the class Order that names a type of the invoice."""
    return Held("src/order/order.py", "Order", name, annotation)


def billed(name: str = "billed") -> Action:
    """A function that takes an order and returns an invoice."""
    return Action(PATH, name, ("Order",), ("Invoice",))


def test_each_other_term_is_a_line_with_the_names_imported_and_a_line_a_function() -> None:
    text = relation_text(Relation((Link("order", 2, (billed(),)),), (), 0))
    assert text == (
        "      relates\n        order  2 names imported\n          billed  Order -> Invoice\n"
    )


def test_one_name_is_said_in_the_singular_and_a_function_returning_none_has_no_arrow() -> None:
    found = Action(PATH, "priced", ("Order",), ())
    text = relation_text(Relation((Link("order", 1, (found,)),), (), 0))
    assert text.splitlines()[1:] == ["        order  1 name imported", "          priced  Order"]


def test_a_domain_that_relates_to_the_term_is_a_line_with_its_functions_and_no_relates_line() -> (
    None
):
    text = relation_text(Relation((), (Relating("src/invoice", (billed(),)),), 0))
    assert text == "      related by  src/invoice\n        billed  Order -> Invoice\n"


def test_a_term_with_nothing_related_says_it_relates_to_no_other_term() -> None:
    assert relation_text(Relation((), (), 0)) == "      relates to no other term\n"


def test_the_names_left_out_are_one_line_with_their_count() -> None:
    text = relation_text(Relation((), (), 3))
    assert text.splitlines()[1] == "      3 names not resolved to a domain: left out"


def test_a_domain_with_no_class_of_the_term_prints_nothing() -> None:
    assert (relation_text(None), relation_json(None)) == ("", None)


def test_past_five_functions_of_a_term_the_rest_is_one_line_with_the_count() -> None:
    link = Link("order", 0, tuple(billed(f"b{place}") for place in range(8)))
    lines = relation_text(Relation((link,), (), 0)).splitlines()
    assert (len(lines), lines[-1]) == (8, "          3 more functions")


def test_past_ten_other_terms_the_rest_is_one_line_with_the_count() -> None:
    links = tuple(Link(f"term{place:02}", 0, (billed(),)) for place in range(13))
    lines = relation_text(Relation(links, (), 0)).splitlines()
    assert lines[-1] == "        3 more terms"
    assert sum(each.startswith("        term") for each in lines) == 10


def test_the_json_holds_the_terms_their_functions_the_domains_and_the_counts_left() -> None:
    document = relation_json(
        Relation((Link("order", 2, (billed(),)),), (Relating("src/shop", (billed(),)),), 1)
    )
    assert document == {
        "relates": [
            {
                "term": "order",
                "imports": 2,
                "functions": [
                    {"path": PATH, "name": "billed", "takes": ["Order"], "gives": ["Invoice"]}
                ],
                "folded": 0,
                "fields": [],
                "fields_folded": 0,
            }
        ],
        "relates_folded": 0,
        "related_by": [
            {
                "domain": "src/shop",
                "functions": [
                    {"path": PATH, "name": "billed", "takes": ["Order"], "gives": ["Invoice"]}
                ],
                "folded": 0,
                "fields": [],
                "fields_folded": 0,
            }
        ],
        "related_by_folded": 0,
        "left_out": 1,
    }


def test_one_function_or_one_name_left_over_is_said_in_the_singular() -> None:
    link = Link("order", 0, tuple(billed(f"b{place}") for place in range(6)))
    lines = relation_text(Relation((link,), (), 1)).splitlines()
    assert (lines[-2], lines[-1]) == (
        "          1 more function",
        "      1 name not resolved to a domain: left out",
    )


def test_a_field_is_a_line_of_its_class_name_and_annotation_after_the_functions_of_its_term() -> (
    None
):
    link = Link("invoice", 1, (billed(),), (holding(),))
    text = relation_text(Relation((link,), (), 0))
    assert text == (
        "      relates\n        invoice  1 name imported\n"
        "          billed  Order -> Invoice\n          Order.invoice: InvoiceId\n"
    )


def test_a_term_related_by_a_field_alone_has_its_fields_and_no_function_lines() -> None:
    text = relation_text(Relation((Link("invoice", 0, (), (holding(),)),), (), 0))
    assert text.splitlines()[1:] == [
        "        invoice  0 names imported",
        "          Order.invoice: InvoiceId",
    ]


def test_a_domain_that_relates_to_the_term_by_a_field_names_the_field_under_it() -> None:
    text = relation_text(Relation((), (Relating("src/order", (), (holding(),)),), 0))
    assert text == "      related by  src/order\n        Order.invoice: InvoiceId\n"


def test_past_five_fields_of_a_term_the_rest_is_one_line_with_the_count() -> None:
    link = Link("invoice", 0, (), tuple(holding(f"f{place}") for place in range(7)))
    lines = relation_text(Relation((link,), (), 0)).splitlines()
    assert (len(lines), lines[-1]) == (8, "          2 more fields")


def test_one_field_left_over_is_said_in_the_singular() -> None:
    link = Link("invoice", 0, (), tuple(holding(f"f{place}") for place in range(6)))
    assert relation_text(Relation((link,), (), 0)).splitlines()[-1] == "          1 more field"


def test_the_json_holds_the_fields_of_a_term_and_of_a_domain_under_a_key_of_their_own() -> None:
    link = Link("invoice", 1, (billed(),), tuple(holding(f"f{place}") for place in range(6)))
    document = json.loads(
        json.dumps(relation_json(Relation((link,), (Relating("src/order", (), (holding(),)),), 0)))
    )
    one, by = document["relates"][0], document["related_by"][0]
    assert one["fields"][0] == {
        "path": "src/order/order.py",
        "class": "Order",
        "name": "f0",
        "annotation": "InvoiceId",
    }
    assert (len(one["fields"]), one["fields_folded"], by["fields_folded"]) == (5, 1, 0)
    assert [each["name"] for each in by["fields"]] == ["invoice"]
