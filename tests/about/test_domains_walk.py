"""The commands of a move reached through a private function or another move, read from texts.

The given of S-0394: parcel and order, the desk and the cli.
"""

import pytest

from flowgraph.about.domains import homes_of
from flowgraph.about.domains_callers import reading_of, with_commands
from flowgraph.about.domains_moves import Command, actions_of
from flowgraph.about.domains_world import states_of, world_of

pytestmark = pytest.mark.view

PARCEL = (
    "class Base: ...\nclass Parcel(Base): ...\nclass SentParcel(Base): ...\n"
    "def sent(parcel: Parcel) -> SentParcel: ...\n"
)
ORDER = (
    "from parcel.parcel import Parcel, sent\n"
    "class Base: ...\nclass Order(Base): ...\nclass ShippedOrder(Base): ...\n"
    "def shipped(order: Order) -> ShippedOrder:\n    made = sent(Parcel())\n    return made\n"
    "def ship_order(id: str) -> None:\n    made = shipped(id)\n    print(made)\n"
)
DESK = (
    "from parcel.parcel import SentParcel, sent\n"
    "def _dropped(id: str) -> str:\n    return sent(id)\n"
    "def drop_parcel(id: str) -> None:\n    made = _dropped(id)\n    print(made)\n"
    "def last_sent(id: str) -> SentParcel | None:\n    return sent(id)\n"
    "def was_sent(id: str) -> bool:\n    return sent(id) is not None\n"
)
CLI = (
    "from order.order import ship_order\nfrom desk.desk import drop_parcel\n"
    "def main(argv: list[str]) -> int:\n    ship_order(argv[0])\n    drop_parcel(argv[0])\n"
    "    return 0\n"
)
TEXTS = {
    "src/parcel/parcel.py": PARCEL,
    "src/order/order.py": ORDER,
    "src/desk/desk.py": DESK,
    "src/cli/cli.py": CLI,
}


def run_by(term: str, texts: dict[str, str]) -> dict[str, tuple[Command, ...]]:
    """The commands of each move of the first domain of the term, by move name."""
    domain = homes_of(term, texts)[0]
    states = states_of(world_of(["parcel", "order"], texts))
    found = with_commands(
        {domain.path: actions_of(domain, texts)}, reading_of(texts), texts, states
    )
    held = found[domain.path]
    assert held is not None
    return {each.name: each.run_by for each in held.moves}


def test_walk_names_the_command_that_reaches_the_move_through_a_private_function() -> None:
    assert Command("drop_parcel", "src/desk") in run_by("parcel", TEXTS)["sent"]


def test_walk_names_the_command_that_reaches_the_move_through_a_move_of_another_term() -> None:
    assert Command("ship_order", "src/order") in run_by("parcel", TEXTS)["sent"]


def test_walk_passes_a_move_of_another_term_and_names_it_nowhere() -> None:
    assert Command("shipped", "src/order") not in run_by("parcel", TEXTS)["sent"]


def test_walk_passes_a_function_that_returns_a_state_of_the_term_and_names_it_nowhere() -> None:
    assert Command("last_sent", "src/desk") not in run_by("parcel", TEXTS)["sent"]


def test_walk_does_not_follow_a_value_that_is_only_compared() -> None:
    assert Command("was_sent", "src/desk") not in run_by("parcel", TEXTS)["sent"]


def test_walk_stops_at_the_first_function_that_returns_no_state() -> None:
    names = [each.name for each in run_by("parcel", TEXTS)["sent"]]
    assert names == ["drop_parcel", "ship_order"]


def test_walk_names_the_command_of_a_move_that_calls_it_directly() -> None:
    assert run_by("order", TEXTS)["shipped"] == (Command("ship_order", "src/order"),)


def test_walk_cuts_a_cycle_of_private_functions_and_names_the_command_once() -> None:
    desk = (
        "from parcel.parcel import sent\n"
        "def _a(id: str) -> str:\n    return _b(id)\n"
        "def _b(id: str) -> str:\n    return _a(id) or sent(id)\n"
        "def cycle_parcel(id: str) -> None:\n    made = _a(id)\n    print(made)\n"
    )
    found = run_by("parcel", {**TEXTS, "src/desk/desk.py": desk})["sent"]
    assert [each.name for each in found] == ["cycle_parcel", "ship_order"]


def test_walk_ignores_a_call_whose_value_is_thrown_away_inside_a_private_function() -> None:
    desk = (
        "from parcel.parcel import sent\n"
        "def _checks(id: str) -> None:\n    sent(id)\n"
        "def check_parcel(id: str) -> None:\n    made = _checks(id)\n    print(made)\n"
    )
    found = run_by("parcel", {**TEXTS, "src/desk/desk.py": desk})["sent"]
    assert [each.name for each in found] == ["ship_order"]


def test_walk_ignores_a_call_whose_value_is_thrown_away_inside_a_move_on_the_way() -> None:
    order = ORDER.replace("made = sent(Parcel())", "sent(Parcel())\n    made = ShippedOrder()")
    found = run_by("parcel", {**TEXTS, "src/order/order.py": order})["sent"]
    assert [each.name for each in found] == ["drop_parcel"]
