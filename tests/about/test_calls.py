"""The calls the public functions of a Python source make, read for the commands of a move."""

import pytest

from flowgraph.about.calls import callers_of

pytestmark = pytest.mark.view


def test_a_public_function_names_the_names_it_calls_and_the_attributes_of_names() -> None:
    found = callers_of(
        "def pack_order(id: str) -> None:\n"
        "    made = packed(find(id))\n"
        "    return shipping.sent(made)\n"
    )
    assert [(each.signature.name, each.names, each.attributes) for each in found] == [
        ("pack_order", frozenset({"packed", "find"}), frozenset({("shipping", "sent")}))
    ]


def test_a_private_function_is_flagged_not_public_and_a_method_is_not_read() -> None:
    source = (
        "def _hidden() -> None:\n    x = packed()\n"
        "class Box:\n    def put(self) -> None:\n        x = packed()\n"
    )
    found = callers_of(source)
    assert [(each.signature.name, each.public, each.names) for each in found] == [
        ("_hidden", False, frozenset({"packed"}))
    ]


def test_a_public_function_is_flagged_public_beside_a_private_one() -> None:
    found = callers_of("def _a() -> None:\n    pass\ndef b(x: int) -> str:\n    pass\n")
    assert [(each.signature.name, each.public) for each in found] == [("_a", False), ("b", True)]


def test_a_call_inside_a_nested_function_counts_for_the_public_function() -> None:
    found = callers_of("def run() -> None:\n    def inner() -> None:\n        x = packed()\n")
    assert found[0].names == frozenset({"packed"})


def test_a_call_of_a_method_of_a_value_is_not_read_as_a_name() -> None:
    found = callers_of(
        "def run(order) -> None:\n    x = order.items.add(1)\n    y = order.sent()\n"
    )
    assert (found[0].names, found[0].attributes) == (frozenset(), frozenset({("order", "sent")}))


def test_a_call_that_stands_alone_as_a_statement_is_left_out() -> None:
    found = callers_of("def checked(id: str) -> None:\n    packed(id)\n    shipping.sent(id)\n")
    assert (found[0].names, found[0].attributes) == (frozenset(), frozenset())


def test_a_call_inside_the_arguments_of_a_statement_call_still_counts() -> None:
    found = callers_of("def run(id: str) -> None:\n    log(packed(id))\n")
    assert (found[0].names, found[0].attributes) == (frozenset({"packed"}), frozenset())


def test_a_call_only_compared_is_left_out() -> None:
    found = callers_of(
        "def asked(id: str) -> bool:\n    return packed(id) is not None and loaded(id) == 1\n"
    )
    assert (found[0].names, found[0].attributes) == (frozenset(), frozenset())


def test_a_call_compared_inside_a_lambda_is_left_out() -> None:
    found = callers_of(
        "def run(rows) -> None:\n    x = [r for r in rows if (lambda: packed(r) == 1)()]\n"
    )
    assert (found[0].names, found[0].attributes) == (frozenset(), frozenset())


def test_a_call_inside_the_arguments_of_a_compared_call_still_counts() -> None:
    found = callers_of("def run(id: str) -> bool:\n    return loaded(packed(id)) == 1\n")
    assert (found[0].names, found[0].attributes) == (frozenset({"packed"}), frozenset())


def test_a_private_function_has_the_type_it_returns_read_when_it_is_annotated() -> None:
    found = callers_of("def _loaded(id: str) -> Parcel:\n    return packed(id)\n")
    assert found[0].signature.gives == ("Parcel",)


def test_a_call_that_stands_alone_as_a_statement_is_kept_as_thrown() -> None:
    found = callers_of(
        "def checked(id: str) -> None:\n    packed(id)\n    await shipping.sent(id)\n"
    )
    assert (found[0].thrown, found[0].thrown_attributes) == (
        frozenset({"packed"}),
        frozenset({("shipping", "sent")}),
    )


def test_a_call_inside_the_arguments_of_a_statement_call_is_not_thrown() -> None:
    found = callers_of("def run(id: str) -> None:\n    log(packed(id))\n")
    assert found[0].thrown == frozenset({"log"})


def test_a_call_only_compared_is_not_thrown() -> None:
    found = callers_of("def asked(id: str) -> bool:\n    return packed(id) is not None\n")
    assert (found[0].thrown, found[0].thrown_attributes) == (frozenset(), frozenset())


def test_a_source_that_is_not_valid_python_raises_syntax_error() -> None:
    with pytest.raises(SyntaxError):
        callers_of("def (\n")
