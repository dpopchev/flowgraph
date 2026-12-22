"""The lines of the actions of a domain, as text and as JSON."""

import pytest

from flowgraph.about.domains_moves import Action, Actions, Command
from flowgraph.about.domains_moves_text import actions_json, actions_text

pytestmark = pytest.mark.view

PATH = "src/shipping/order.py"


def move(name: str, takes: str = "Order", gives: str = "PackedOrder") -> Action:
    """A function of the module that takes one type and returns another."""
    return Action(PATH, name, (takes,), (gives,))


def test_the_moves_are_one_line_each_with_the_type_taken_and_the_type_returned() -> None:
    text = actions_text(Actions((move("packed"), move("sent", "PackedOrder", "SentOrder")), ()), 10)
    assert text == (
        "      states\n"
        "        packed  Order -> PackedOrder\n"
        "        sent  PackedOrder -> SentOrder\n"
    )


def test_the_updates_follow_the_moves_with_the_type_they_take_alone() -> None:
    text = actions_text(Actions((move("packed"),), (move("renamed", "Order", "Order"),)), 10)
    assert text == (
        "      states\n"
        "        packed  Order -> PackedOrder\n"
        "      updates\n"
        "        renamed  Order\n"
    )


def test_a_domain_with_no_move_says_it_has_no_change_of_state_and_lists_its_updates() -> None:
    text = actions_text(Actions((), (move("renamed", "Order", "Order"),)), 10)
    assert text == "      no other state\n      updates\n        renamed  Order\n"


def test_a_domain_with_no_move_and_no_update_says_only_that_it_has_no_change_of_state() -> None:
    assert actions_text(Actions((), ()), 10) == "      no other state\n"


def test_past_the_first_ten_the_rest_of_the_moves_are_one_line_with_the_count() -> None:
    found = tuple(move(f"m{place:02}") for place in range(13))
    lines = actions_text(Actions(found, ()), 10).splitlines()
    assert (len(lines), lines[1], lines[10], lines[11]) == (
        12,
        "        m00  Order -> PackedOrder",
        "        m09  Order -> PackedOrder",
        "        3 more states",
    )


def test_past_the_first_ten_the_rest_of_the_updates_are_one_line_with_the_count() -> None:
    found = tuple(move(f"u{place:02}", "Order", "Order") for place in range(11))
    assert actions_text(Actions((), found), 10).endswith(
        "        u09  Order\n        1 more updates\n"
    )


def test_a_move_that_takes_or_returns_several_types_names_them_all() -> None:
    both = Action(PATH, "amended", ("TaskState",), ("Task", "StartedTask"))
    assert actions_text(Actions((both,), ()), 10).endswith(
        "amended  TaskState -> Task, StartedTask\n"
    )


def test_the_json_of_a_domain_holds_the_moves_and_the_updates_with_the_module_of_each() -> None:
    found = actions_json(Actions((move("packed"),), (move("renamed", "Order", "Order"),)), 10)
    assert found == {
        "moves": {
            "actions": [
                {
                    "path": PATH,
                    "name": "packed",
                    "takes": ["Order"],
                    "gives": ["PackedOrder"],
                    "run_by": [],
                }
            ],
            "folded": 0,
        },
        "updates": {
            "actions": [{"path": PATH, "name": "renamed", "takes": ["Order"], "gives": ["Order"]}],
            "folded": 0,
        },
    }


def test_the_json_folds_the_moves_past_the_first_ten_to_a_count() -> None:
    found = actions_json(Actions(tuple(move(f"m{place:02}") for place in range(12)), ()), 10)
    assert found == {
        "moves": {
            "actions": [
                {
                    "path": PATH,
                    "name": f"m{place:02}",
                    "takes": ["Order"],
                    "gives": ["PackedOrder"],
                    "run_by": [],
                }
                for place in range(10)
            ],
            "folded": 2,
        },
        "updates": {"actions": [], "folded": 0},
    }


def test_the_json_of_a_domain_with_no_class_named_after_the_term_is_null() -> None:
    assert actions_json(None, 10) is None


def test_commands_of_a_move_are_one_run_by_line_each_and_the_rest_a_count() -> None:
    commands = tuple(Command(f"c{place}", "src/desk") for place in range(5))
    made = Action(PATH, "packed", ("Order",), ("PackedOrder",), commands)
    lines = actions_text(Actions((made,), ()), 10).splitlines()
    assert lines[1:] == [
        "        packed  Order -> PackedOrder",
        "          run by  c0  src/desk",
        "          run by  c1  src/desk",
        "          run by  c2  src/desk",
        "          2 more commands",
    ]


def test_commands_of_a_move_are_in_the_json_as_a_name_and_a_domain_each() -> None:
    made = Action(PATH, "packed", ("Order",), ("PackedOrder",), (Command("pack", "src/desk"),))
    document = actions_json(Actions((made, move("sent")), ()), 10)
    assert document is not None
    assert [each["run_by"] for each in document["moves"]["actions"]] == [  # type: ignore[index]
        [{"name": "pack", "domain": "src/desk"}],
        [],
    ]
