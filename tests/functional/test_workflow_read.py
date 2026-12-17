"""The criterion of S-0346: fgraph about of a workflow lists its activities in order, each with
who does it, as text and as JSON.

Run end to end in process on a record in a temporary directory: the workflow order-to-cash, its
activities place-order, pay-order and ship-order part of it and joined by followed-by, the first
two done-by customer and the last done-by warehouse. Each term is added a minute after the one
before it, so a tie goes to the one added first. The text held for a record with no workflow is
the one the code printed before the workflow was read.
"""

import json
from datetime import timedelta
from pathlib import Path
from typing import Any

import pytest

from tests.functional.command import NOW, fgraph

pytestmark = pytest.mark.functional

TERMS = (
    "order-to-cash",
    "place-order",
    "pay-order",
    "ship-order",
    "customer",
    "warehouse",
    "followed-by",
    "done-by",
)
CATEGORIES = (
    ("order-to-cash", "workflow"),
    ("place-order", "activity"),
    ("pay-order", "activity"),
    ("ship-order", "activity"),
    ("customer", "actor"),
    ("warehouse", "actor"),
    ("followed-by", "relation"),
    ("done-by", "relation"),
)
RELATIONS = (
    ("place-order", "part-of", "order-to-cash"),
    ("pay-order", "part-of", "order-to-cash"),
    ("ship-order", "part-of", "order-to-cash"),
    ("place-order", "followed-by", "pay-order"),
    ("pay-order", "followed-by", "ship-order"),
    ("place-order", "done-by", "customer"),
    ("pay-order", "done-by", "customer"),
    ("ship-order", "done-by", "warehouse"),
)
GIVEN = (
    "  activities (3)\n"
    "    1  place-order  by customer  then pay-order\n"
    "    2  pay-order  by customer  then ship-order\n"
    "    3  ship-order  by warehouse\n"
)
LOOP = (
    "  activities (3)\n"
    "    1  place-order  by customer  then pay-order\n"
    "    2  pay-order  by customer  then ship-order  back to place-order\n"
    "    3  ship-order  by warehouse\n"
)
PLAIN = "order-to-cash\n  means  the order-to-cash\n  added  2026-01-01 UTC\n"


def run(record: Path, *argv: str, minute: int = 0) -> str:
    """The output of the command run that many minutes after the first, asserted to exit 0."""
    outcome = fgraph([*argv], record, NOW + timedelta(minutes=minute))
    assert outcome.status == 0, outcome.err
    return outcome.out


def activities(record: Path, name: str = "order-to-cash") -> str:
    """The lines of fgraph about of the term from its activities on, empty for none."""
    text = run(record, "about", name)
    return text[text.find("  activities") :] if "  activities" in text else ""


def held(record: Path, name: str = "order-to-cash") -> dict[str, Any]:
    """The JSON document of fgraph about of the term."""
    return json.loads(run(record, "about", name, "--format", "json"))


def term(record: Path, name: str, category: str, minute: int) -> None:
    """Add a term of that name and category, that many minutes after the first."""
    run(record, "add", "term", name, "--means", f"the {name}", minute=minute)
    run(record, "amend", name, "--category", category, minute=minute)


def activity(record: Path, name: str, minute: int, workflow: str = "order-to-cash") -> None:
    """Add an activity of that name, part of the workflow, that many minutes after the first."""
    term(record, name, "activity", minute)
    run(record, "relate", name, "part-of", workflow, minute=minute)


@pytest.fixture
def plain(tmp_path: Path) -> Path:
    """The terms of the Given, each a minute after the one before, with no category or relation."""
    for minute, name in enumerate(TERMS):
        run(tmp_path, "add", "term", name, "--means", f"the {name}", minute=minute)
    return tmp_path


@pytest.fixture
def record(plain: Path) -> Path:
    """The record of the Given."""
    for name, category in CATEGORIES:
        run(plain, "amend", name, "--category", category, minute=10)
    for relation in RELATIONS:
        run(plain, "relate", *relation, minute=10)
    return plain


def test_about_a_workflow_lists_its_activities_in_order_each_with_its_actor(record: Path) -> None:
    assert activities(record) == GIVEN


def test_the_activities_follow_the_head_of_the_workflow(record: Path) -> None:
    assert run(record, "about", "order-to-cash").startswith(
        "order-to-cash\n  means  the order-to-cash\n  category  workflow\n"
        "  parts  pay-order, place-order, ship-order\n  added  2026-01-01 UTC\n  activities (3)\n"
    )


def test_the_json_of_a_workflow_holds_its_activities_in_order(record: Path) -> None:
    assert held(record)["activities"] == [
        {"name": "place-order", "actors": ["customer"], "then": ["pay-order"], "back_to": []},
        {"name": "pay-order", "actors": ["customer"], "then": ["ship-order"], "back_to": []},
        {"name": "ship-order", "actors": ["warehouse"], "then": [], "back_to": []},
    ]


@pytest.mark.parametrize("name", ["place-order", "customer", "followed-by"])
def test_the_json_of_a_term_of_no_workflow_has_no_key_activities(record: Path, name: str) -> None:
    assert "activities" not in held(record, name)


@pytest.mark.parametrize("name", ["place-order", "customer", "followed-by"])
def test_the_text_of_a_term_of_no_workflow_lists_no_activities(record: Path, name: str) -> None:
    assert activities(record, name) == ""


def test_a_record_with_no_workflow_prints_what_it_printed_before(plain: Path) -> None:
    assert run(plain, "about", "order-to-cash") == PLAIN


def test_a_workflow_with_no_activity_prints_no_line_of_them(plain: Path) -> None:
    run(plain, "amend", "order-to-cash", "--category", "workflow")
    assert activities(plain) == ""


def test_the_json_of_a_workflow_with_no_activity_holds_none(plain: Path) -> None:
    run(plain, "amend", "order-to-cash", "--category", "workflow")
    assert held(plain)["activities"] == []


def test_an_activity_with_no_actor_is_listed_still(record: Path) -> None:
    run(record, "relate", "ship-order", "done-by", "warehouse", "--remove")
    assert activities(record).endswith("    3  ship-order  by no actor\n")


def test_an_activity_with_two_actors_lists_both(record: Path) -> None:
    term(record, "courier", "actor", 20)
    run(record, "relate", "ship-order", "done-by", "courier")
    assert activities(record).endswith("    3  ship-order  by warehouse, courier\n")


def test_the_json_of_an_activity_with_two_actors_holds_both(record: Path) -> None:
    term(record, "courier", "actor", 20)
    run(record, "relate", "ship-order", "done-by", "courier")
    assert held(record)["activities"][2]["actors"] == ["warehouse", "courier"]


def test_an_activity_joined_to_no_other_is_listed_last(record: Path) -> None:
    activity(record, "audit-order", 20)
    assert activities(record).endswith("    4  audit-order  by no actor\n")


def test_an_activity_followed_by_itself_is_listed_once_going_back_to_itself(record: Path) -> None:
    run(record, "relate", "pay-order", "followed-by", "pay-order")
    assert activities(record) == GIVEN.replace(
        "then ship-order\n", "then ship-order  back to pay-order\n"
    )


def test_a_loop_with_no_start_is_listed_from_the_activity_added_first(record: Path) -> None:
    run(record, "relate", "pay-order", "followed-by", "place-order")
    assert activities(record) == LOOP


def test_the_json_of_a_loop_holds_the_step_back(record: Path) -> None:
    run(record, "relate", "pay-order", "followed-by", "place-order")
    assert held(record)["activities"][1]["back_to"] == ["place-order"]


def test_several_starts_come_in_the_order_added_before_what_they_lead_to(record: Path) -> None:
    activity(record, "check-order", 20)
    run(record, "relate", "check-order", "followed-by", "pay-order")
    assert activities(record).splitlines()[1:3] == [
        "    1  place-order  by customer  then pay-order",
        "    2  check-order  by no actor  then pay-order",
    ]


def test_one_followed_by_two_lists_both_after_it_in_the_order_added(record: Path) -> None:
    activity(record, "cancel-order", 20)
    run(record, "relate", "place-order", "followed-by", "cancel-order")
    assert activities(record).splitlines() == [
        "  activities (4)",
        "    1  place-order  by customer  then pay-order, cancel-order",
        "    2  pay-order  by customer  then ship-order",
        "    3  ship-order  by warehouse",
        "    4  cancel-order  by no actor",
    ]


def test_a_renamed_activity_keeps_its_place(record: Path) -> None:
    run(record, "relate", "pay-order", "followed-by", "place-order")
    run(record, "amend", "place-order", "--name", "start-order", minute=30)
    assert activities(record) == LOOP.replace("place-order", "start-order")


def test_a_followed_by_taken_back_leaves_the_activity_listed(record: Path) -> None:
    run(record, "relate", "pay-order", "followed-by", "ship-order", "--remove")
    assert activities(record).splitlines()[2:] == [
        "    2  pay-order  by customer",
        "    3  ship-order  by warehouse",
    ]


def test_a_term_whose_category_activity_is_taken_back_is_no_activity(record: Path) -> None:
    run(record, "amend", "ship-order", "--category", "none")
    assert activities(record).splitlines() == [
        "  activities (2)",
        "    1  place-order  by customer  then pay-order",
        "    2  pay-order  by customer",
    ]


def test_a_workflow_whose_category_is_taken_back_lists_no_activity(record: Path) -> None:
    run(record, "amend", "order-to-cash", "--category", "none")
    assert "activities" not in held(record)


def test_the_text_of_a_workflow_whose_category_is_taken_back_lists_none(record: Path) -> None:
    run(record, "amend", "order-to-cash", "--category", "none")
    assert activities(record) == ""


def test_a_workflow_in_the_workflow_is_no_activity_of_it(record: Path) -> None:
    term(record, "fulfil", "workflow", 20)
    run(record, "relate", "fulfil", "part-of", "order-to-cash")
    run(record, "relate", "ship-order", "followed-by", "fulfil")
    assert activities(record) == GIVEN


def test_an_activity_of_two_workflows_is_listed_in_each(record: Path) -> None:
    term(record, "returns", "workflow", 20)
    run(record, "relate", "ship-order", "part-of", "returns")
    assert held(record, "returns")["activities"] == [
        {"name": "ship-order", "actors": ["warehouse"], "then": [], "back_to": []}
    ]


def test_an_activity_of_two_workflows_stays_in_the_first(record: Path) -> None:
    term(record, "returns", "workflow", 20)
    run(record, "relate", "ship-order", "part-of", "returns")
    assert activities(record) == GIVEN


def test_a_relation_of_another_name_is_no_step_and_no_actor(record: Path) -> None:
    for minute, name in enumerate(("cancels", "approved-by"), 20):
        term(record, name, "relation", minute)
    run(record, "relate", "ship-order", "cancels", "place-order")
    run(record, "relate", "pay-order", "approved-by", "warehouse")
    assert activities(record) == GIVEN
