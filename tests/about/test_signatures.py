"""The aliases and the public functions a Python source holds, read for the actions of a domain."""

import pytest

from flowgraph.about.signatures import Alias, Signature, signatures_of

pytestmark = pytest.mark.view


def test_a_public_function_names_the_types_it_takes_and_the_type_it_returns() -> None:
    read = signatures_of("def packed(order: Order, note: str) -> PackedOrder: ...\n")
    assert read.functions == (Signature("packed", 1, ("Order", "str"), ("PackedOrder",)),)


def test_a_private_function_and_a_method_are_not_read() -> None:
    source = (
        "def _hidden(a: Order) -> Order: ...\n"
        "class Box:\n"
        "    def put(self, a: Order) -> Order: ...\n"
    )
    assert signatures_of(source).functions == ()


def test_an_async_function_is_read_and_a_parameter_with_no_annotation_names_nothing() -> None:
    read = signatures_of("async def sent(order: PackedOrder, extra) -> SentOrder: ...\n")
    assert read.functions == (Signature("sent", 1, ("PackedOrder",), ("SentOrder",)),)


def test_a_type_parameter_is_read_as_the_names_of_its_bound() -> None:
    read = signatures_of("def renamed[W: Order | PackedOrder](item: W, name: str) -> W: ...\n")
    assert read.functions == (
        Signature("renamed", 1, ("Order", "PackedOrder", "str"), ("Order", "PackedOrder")),
    )


def test_a_union_with_a_bar_is_an_alias_whether_assigned_or_declared_with_type() -> None:
    read = signatures_of("Open = Order | PackedOrder\ntype Closed = SentOrder | Lost\n")
    assert read.aliases == (
        Alias("Open", ("Order", "PackedOrder")),
        Alias("Closed", ("SentOrder", "Lost")),
    )


def test_a_name_bound_to_one_type_or_to_a_call_is_no_alias() -> None:
    assert signatures_of("Same = Order\nMade = make()\n").aliases == ()


def test_a_source_that_is_not_valid_python_raises_syntax_error() -> None:
    with pytest.raises(SyntaxError):
        signatures_of("def (:\n")


def test_a_type_parameter_with_no_bound_names_no_type() -> None:
    read = signatures_of("def kept[Part](new: Part | None, order: Order) -> Part: ...\n")
    assert read.functions == (Signature("kept", 1, ("Order",), ()),)
