"""The actions of a domain that change the state of a term: moves and updates, read from texts."""

import pytest

from flowgraph.about.domains import homes_of
from flowgraph.about.domains_moves import Action, Actions, actions_of

pytestmark = pytest.mark.view

SHIPPING = (
    "class Base: ...\n"
    "class Order(Base):\n    total: int\n"
    "class PackedOrder(Base):\n    total: int\n"
    "class SentOrder(Base):\n    total: int\n"
    "def packed(order: Order) -> PackedOrder: ...\n"
    "def sent(order: PackedOrder) -> SentOrder: ...\n"
    "def make_order(total: str) -> Order: ...\n"
    "def renamed(order: Order, name: str) -> Order: ...\n"
    "def _hidden(order: Order) -> PackedOrder: ...\n"
)


PAIR = "class Base: ...\nclass Order(Base): ...\nclass PackedOrder(Base): ...\n"


def moves(term: str, texts: dict[str, str], domain: int = 0) -> Actions | None:
    """The actions of the domain at that place in the listing of the term from the texts."""
    return actions_of(homes_of(term, texts)[domain], texts)


def test_a_function_that_takes_a_type_of_the_term_and_returns_a_kin_one_is_a_move() -> None:
    found = moves("order", {"src/shipping/order.py": SHIPPING})
    assert found is not None
    assert found.moves == (
        Action("src/shipping/order.py", "packed", ("Order",), ("PackedOrder",)),
        Action("src/shipping/order.py", "sent", ("PackedOrder",), ("SentOrder",)),
    )


def test_a_function_that_returns_the_type_it_takes_is_an_update() -> None:
    found = moves("order", {"src/shipping/order.py": SHIPPING})
    assert found is not None
    assert found.updates == (Action("src/shipping/order.py", "renamed", ("Order",), ("Order",)),)


def test_a_function_that_takes_no_type_of_the_domain_or_is_private_is_in_neither() -> None:
    found = moves("order", {"src/shipping/order.py": SHIPPING})
    assert found is not None
    names = [each.name for each in (*found.moves, *found.updates)]
    assert ("make_order" in names, "_hidden" in names) == (False, False)


def test_a_union_alias_joins_the_types_it_names_with_the_class_of_the_term() -> None:
    text = (
        "class Order: ...\nclass PackedOrder: ...\nclass Lost: ...\n"
        "type Open = Order | PackedOrder\n"
        "def packed(order: Open) -> PackedOrder: ...\n"
        "def lost(order: Order) -> Lost: ...\n"
    )
    found = moves("order", {"src/shipping/order.py": text})
    assert found is not None
    assert [(each.name, each.takes, each.gives) for each in found.moves] == [
        ("packed", ("Open",), ("PackedOrder",))
    ]


def test_a_type_parameter_bound_to_a_union_of_the_term_is_an_update() -> None:
    text = (
        "class Order: ...\nclass PackedOrder: ...\nOpen = Order | PackedOrder\n"
        "def noted[W: Open](order: W, line: str) -> W: ...\n"
    )
    found = moves("order", {"src/shipping/order.py": text})
    assert found is not None
    assert [(each.name, each.takes) for each in found.updates] == [("noted", ("Open",))]


def test_a_class_of_another_base_or_of_none_is_no_kin_of_the_term() -> None:
    text = (
        "class Base: ...\nclass Other: ...\nclass Order(Base): ...\nclass Label(Other): ...\n"
        "def labelled(order: Order) -> Label: ...\n"
    )
    found = moves("order", {"src/shipping/order.py": text})
    assert found == Actions((), (), frozenset({"Order"}))


def test_a_domain_with_a_class_named_after_the_term_and_no_such_function_has_none() -> None:
    assert moves("order", {"src/shipping/order.py": "class Order:\n    total: int\n"}) == Actions(
        (), (), frozenset({"Order"})
    )


def test_a_home_with_no_class_named_after_the_term_has_no_actions_at_all() -> None:
    assert moves("order", {"src/shipping/order.py": "class Label: ...\n"}) is None


def test_a_folder_home_reads_the_functions_of_each_of_its_files() -> None:
    texts = {
        "src/shipping/order/model.py": PAIR,
        "src/shipping/order/moves.py": "def packed(order: Order) -> PackedOrder: ...\n",
    }
    found = moves("order", texts)
    assert found is not None
    assert [(each.path, each.name) for each in found.moves] == [
        ("src/shipping/order/moves.py", "packed")
    ]


def test_a_file_home_reads_the_files_of_its_package_and_no_other_package() -> None:
    texts = {
        "src/shop/shipping/order.py": PAIR,
        "src/shop/shipping/moves.py": "def packed(order: Order) -> PackedOrder: ...\n",
        "src/shop/billing/moves.py": "def paid(order: Order) -> PackedOrder: ...\n",
    }
    found = moves("order", texts)
    assert found is not None
    assert [each.name for each in found.moves] == ["packed"]


def test_a_loose_module_of_the_top_package_reads_itself_alone() -> None:
    texts = {
        "src/shop/order.py": PAIR + "def packed(order: Order) -> PackedOrder: ...\n",
        "src/shop/other.py": "def sent(order: Order) -> PackedOrder: ...\n",
        "src/shop/billing/main.py": "x = 1\n",
    }
    found = moves("order", texts)
    assert found is not None
    assert [each.name for each in found.moves] == ["packed"]


def test_a_file_that_is_not_valid_python_in_the_domain_holds_no_function() -> None:
    texts = {
        "src/shop/shipping/order.py": "class Order: ...\ndef renamed(order: Order) -> Order: ...\n",
        "src/shop/shipping/broken.py": "def (:\n",
    }
    found = moves("order", texts)
    assert found is not None
    assert [each.name for each in found.updates] == ["renamed"]
