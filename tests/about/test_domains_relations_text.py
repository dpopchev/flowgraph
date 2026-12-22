"""The lines of the actions that relate a term to another, as text and as JSON."""

import pytest

from flowgraph.about.domains_moves import Action
from flowgraph.about.domains_relations import Link, Relating, Relation
from flowgraph.about.domains_relations_text import relation_json, relation_text

pytestmark = pytest.mark.view

PATH = "src/invoice/invoice.py"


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
