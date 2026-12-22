"""The commands of a move: public functions of the region that call it, read from texts."""

import pytest

from flowgraph.about.domains import homes_of
from flowgraph.about.domains_callers import reading_of, with_commands
from flowgraph.about.domains_moves import Command, actions_of
from flowgraph.about.domains_world import states_of, world_of

pytestmark = pytest.mark.view

SHIPPING = (
    "class Base: ...\n"
    "class Order(Base): ...\n"
    "class PackedOrder(Base): ...\n"
    "class SentOrder(Base): ...\n"
    "def packed(order: Order) -> PackedOrder: ...\n"
    "def sent(order: PackedOrder) -> SentOrder: ...\n"
    "def pack_order(id: str) -> None:\n    made = packed(id)\n    save(made)\n"
    "def checked(id: str) -> None:\n    packed(id)\n"
    "def rebuilt(raw: str) -> PackedOrder:\n    return packed(raw)\n"
    "def _quietly(id: str) -> None:\n    made = packed(id)\n    save(made)\n"
)
HELPERS = (
    "def _toss(id: str) -> None:\n    made = packed(id)\n    save(made)\n"
    "def _loaded(id: str) -> PackedOrder:\n    return packed(id)\n"
    "def _asked(id: str) -> bool:\n    made = packed(id)\n    return made is not None\n"
    "def toss_order(id: str) -> None:\n    _toss(id)\n"
    "def load_order(id: str) -> None:\n    _loaded(id)\n"
    "def ask_order(id: str) -> bool:\n    return _asked(id) == True\n"
)
DESK = "from shipping.order import sent\ndef send_parcel(id: str) -> str:\n    return sent(id)\n"


def run_by(texts: dict[str, str]) -> dict[str, tuple[Command, ...]]:
    """The commands of each move of the first domain of the term order, by move name."""
    domain = homes_of("order", texts)[0]
    states = states_of(world_of(["order"], texts))
    found = with_commands(
        {domain.path: actions_of(domain, texts)}, reading_of(texts), texts, states
    )
    held = found[domain.path]
    assert held is not None
    return {each.name: each.run_by for each in held.moves}


def test_a_public_function_that_calls_the_move_is_its_command_with_the_folder_that_holds_it() -> (
    None
):
    found = run_by({"src/shipping/order.py": SHIPPING, "src/desk/desk.py": DESK})
    assert found["packed"] == (Command("pack_order", "src/shipping"),)


def test_a_command_of_another_domain_is_named_through_the_from_import_of_its_module() -> None:
    found = run_by({"src/shipping/order.py": SHIPPING, "src/desk/desk.py": DESK})
    assert found["sent"] == (Command("send_parcel", "src/desk"),)


def test_a_function_that_returns_a_type_of_the_family_is_no_command() -> None:
    found = run_by({"src/shipping/order.py": SHIPPING})
    assert "rebuilt" not in [each.name for each in found["packed"]]


def test_a_function_that_throws_the_value_away_is_no_command() -> None:
    found = run_by({"src/shipping/order.py": SHIPPING})
    assert "checked" not in [each.name for each in found["packed"]]


def test_a_private_function_that_calls_the_move_is_no_command() -> None:
    found = run_by({"src/shipping/order.py": SHIPPING})
    assert "_quietly" not in [each.name for each in found["packed"]]


def test_a_move_no_public_function_calls_has_no_command() -> None:
    assert run_by({"src/shipping/order.py": SHIPPING})["sent"] == ()


def test_a_call_through_the_attribute_of_a_package_the_move_is_in_is_resolved() -> None:
    desk = (
        "from shipping import order\ndef send_parcel(id: str) -> str:\n    return order.sent(id)\n"
    )
    texts = {"src/shipping/order.py": SHIPPING, "src/desk/desk.py": desk}
    assert run_by(texts)["sent"] == (Command("send_parcel", "src/desk"),)


def test_a_call_of_a_name_another_module_binds_is_not_a_call_of_the_move() -> None:
    desk = (
        "def sent(order: str) -> str: ...\ndef send_parcel(id: str) -> str:\n    return sent(id)\n"
    )
    texts = {"src/shipping/order.py": SHIPPING, "src/desk/desk.py": desk}
    assert run_by(texts)["sent"] == ()


def test_a_file_that_is_not_valid_python_holds_no_command() -> None:
    texts = {"src/shipping/order.py": SHIPPING, "src/desk/desk.py": "def (\n"}
    assert run_by(texts)["packed"] == (Command("pack_order", "src/shipping"),)


def test_a_public_function_that_calls_a_helper_as_a_statement_is_a_command_of_its_move() -> None:
    found = run_by({"src/shipping/order.py": SHIPPING + HELPERS})
    assert Command("toss_order", "src/shipping") in found["packed"]


def test_a_function_that_calls_a_helper_returning_a_state_as_a_statement_is_no_command() -> None:
    found = run_by({"src/shipping/order.py": SHIPPING + HELPERS})
    assert "load_order" not in [each.name for each in found["packed"]]


def test_a_public_function_that_only_compares_what_a_helper_returns_is_no_command() -> None:
    found = run_by({"src/shipping/order.py": SHIPPING + HELPERS})
    assert "ask_order" not in [each.name for each in found["packed"]]
