"""The from-imports and the top-level names of a module, read from its text."""

import pytest

from flowgraph.about.imports import Import, bound_of

pytestmark = pytest.mark.view


def test_a_from_import_is_kept_with_its_module_its_name_and_the_name_it_has_here() -> None:
    found = bound_of("from order.order import Order, Rate as Price\n")
    assert found.imports == (
        Import("order.order", 0, "Order", "Order"),
        Import("order.order", 0, "Rate", "Price"),
    )


def test_a_relative_import_keeps_the_count_of_its_dots_and_a_star_is_left_out() -> None:
    found = bound_of("from .model import Order\nfrom ..shared import *\nimport os\n")
    assert found.imports == (Import("model", 1, "Order", "Order"),)


def test_an_import_inside_a_function_or_a_type_check_block_is_kept() -> None:
    found = bound_of("if TYPE_CHECKING:\n    from a import A\ndef f():\n    from b import B\n")
    assert [each.name for each in found.imports] == ["A", "B"]


def test_the_names_a_module_binds_at_its_top_level_are_classes_functions_and_assignments() -> None:
    found = bound_of("class A: ...\ndef f(): ...\nB = 1\nC: int = 2\ntype D = A | int\nx.y = 1\n")
    assert found.defined == {"A", "f", "B", "C", "D"}


def test_a_source_that_is_not_python_raises_a_syntax_error() -> None:
    with pytest.raises(SyntaxError):
        bound_of("class A(:\n")
