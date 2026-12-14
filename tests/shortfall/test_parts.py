"""The match of a type to a term and the wholes a term is part of."""

import pytest

from flowgraph.shortfall.parts import class_names, matches, squashed, wholes_of

pytestmark = pytest.mark.view


def test_squashed_lowers_removes_hyphen_and_underscore_and_drops_one_trailing_s() -> None:
    assert squashed("Order_Line-Tags") == "orderlinetag"


def test_the_three_spellings_of_a_name_agree() -> None:
    assert [matches(name, "order-line") for name in ("OrderLine", "order-line", "order_lines")] == [
        True,
        True,
        True,
    ]


def test_another_name_does_not_match() -> None:
    assert not matches("OrderTag", "order-line")


def test_the_wholes_of_a_term_are_its_part_of_ancestors_nearest_first() -> None:
    part_of = {"line-note": ["order-line"], "order-line": ["order"]}
    assert wholes_of("line-note", part_of) == ["order-line", "order"]


def test_a_term_part_of_two_wholes_lists_each_once_nearest_first() -> None:
    part_of = {"a": ["b", "c"], "b": ["d"], "c": ["d"]}
    assert wholes_of("a", part_of) == ["b", "c", "d"]


def test_a_term_with_no_part_of_has_no_wholes() -> None:
    assert wholes_of("note", {}) == []


@pytest.mark.edge
def test_a_cycle_of_part_of_ends_and_leaves_the_term_out() -> None:
    assert wholes_of("a", {"a": ["b"], "b": ["a"]}) == ["b"]


def test_class_names_are_the_top_level_classes_of_a_source() -> None:
    source = (
        "class A:\n    class Inner: ...\n\n\ndef f():\n    class Local: ...\n\n\nclass B: ...\n"
    )
    assert class_names(source) == ["A", "B"]


@pytest.mark.edge
def test_a_source_that_is_not_python_raises_syntax_error() -> None:
    with pytest.raises(SyntaxError):
        class_names("class (:")
