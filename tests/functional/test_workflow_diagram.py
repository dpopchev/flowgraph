"""The criterion of S-0346, its diagram: fgraph terms WORKFLOW --format mermaid draws a workflow
named alone with its activities, their order and who does each.

Run end to end in process on the record of the Given of tests/functional/test_workflow_read.py.
Any other term, several names and a record with no workflow are drawn as before, and the text and
the JSON of fgraph terms stay narrowed to the names given.
"""

import json
from pathlib import Path

import pytest

from tests.functional.test_workflow_read import CATEGORIES, RELATIONS, TERMS, activity, run, term

pytestmark = pytest.mark.functional

GIVEN = (
    "flowchart TD\n"
    '  t_customer["customer"]:::actor\n'
    '  t_order_to_cash["order-to-cash"]:::workflow\n'
    '  t_pay_order["pay-order"]:::activity\n'
    '  t_place_order["place-order"]:::activity\n'
    '  t_ship_order["ship-order"]:::activity\n'
    '  t_warehouse["warehouse"]:::actor\n'
    "  t_pay_order -->|part-of| t_order_to_cash\n"
    "  t_place_order -->|part-of| t_order_to_cash\n"
    "  t_ship_order -->|part-of| t_order_to_cash\n"
    "  t_pay_order -->|done-by| t_customer\n"
    "  t_pay_order -->|followed-by| t_ship_order\n"
    "  t_place_order -->|done-by| t_customer\n"
    "  t_place_order -->|followed-by| t_pay_order\n"
    "  t_ship_order -->|done-by| t_warehouse\n"
)
NARROW = (
    "flowchart TD\n"
    '  t_order_to_cash["order-to-cash"]:::workflow\n'
    '  t_place_order["place-order"]:::activity\n'
    "  t_place_order -->|part-of| t_order_to_cash\n"
)


def diagram(record: Path, *names: str) -> str:
    """What fgraph terms prints in Mermaid for the names."""
    return run(record, "terms", *names, "--format", "mermaid")


def node(name: str) -> str:
    """The id of the node of a term in the diagram."""
    return "t_" + name.replace("-", "_")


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


def test_a_workflow_named_alone_is_drawn_with_its_activities_and_actors(record: Path) -> None:
    assert diagram(record, "order-to-cash") == GIVEN


def test_a_workflow_named_twice_is_drawn_as_named_once(record: Path) -> None:
    assert diagram(record, "order-to-cash", "order-to-cash") == GIVEN


def test_several_names_narrow_the_diagram_as_before(record: Path) -> None:
    assert diagram(record, "order-to-cash", "place-order") == NARROW


def test_an_activity_named_alone_is_drawn_alone(record: Path) -> None:
    assert diagram(record, "pay-order") == 'flowchart TD\n  t_pay_order["pay-order"]:::activity\n'


def test_a_term_of_no_category_named_alone_is_drawn_alone(plain: Path) -> None:
    assert diagram(plain, "order-to-cash") == 'flowchart TD\n  t_order_to_cash["order-to-cash"]\n'


def test_the_category_actor_beside_the_workflow_draws_its_actors_alone(record: Path) -> None:
    drawn = run(record, "terms", "order-to-cash", "--category", "actor", "--format", "mermaid")
    assert drawn == (
        'flowchart TD\n  t_customer["customer"]:::actor\n  t_warehouse["warehouse"]:::actor\n'
    )


def test_a_loop_is_drawn_as_a_step_back(record: Path) -> None:
    run(record, "relate", "pay-order", "followed-by", "place-order")
    assert "  t_pay_order -->|followed-by| t_place_order\n" in diagram(record, "order-to-cash")


def test_an_activity_joined_to_none_with_no_actor_is_drawn_still(record: Path) -> None:
    activity(record, "audit-order", 20)
    assert diagram(record, "order-to-cash") == GIVEN.replace(
        '  t_customer["customer"]:::actor\n',
        '  t_audit_order["audit-order"]:::activity\n  t_customer["customer"]:::actor\n',
    ).replace(
        "  t_pay_order -->|part-of|",
        "  t_audit_order -->|part-of| t_order_to_cash\n  t_pay_order -->|part-of|",
    )


def test_an_activity_of_another_workflow_is_not_drawn(record: Path) -> None:
    term(record, "returns", "workflow", 20)
    activity(record, "refund-order", 21, "returns")
    run(record, "relate", "ship-order", "followed-by", "refund-order")
    assert "refund" not in diagram(record, "order-to-cash")


def test_another_workflow_of_an_activity_is_not_drawn(record: Path) -> None:
    term(record, "returns", "workflow", 20)
    run(record, "relate", "ship-order", "part-of", "returns")
    assert diagram(record, "order-to-cash") == GIVEN


def test_the_diagram_and_the_list_hold_the_same_steps_of_a_loop(record: Path) -> None:
    run(record, "relate", "pay-order", "followed-by", "place-order")
    listed = json.loads(run(record, "about", "order-to-cash", "--format", "json"))["activities"]
    steps = {
        f"  {node(each['name'])} -->|followed-by| {node(to)}"
        for each in listed
        for to in [*each["then"], *each["back_to"]]
    }
    drawn = {line for line in diagram(record, "order-to-cash").splitlines() if "followed" in line}
    assert steps == drawn


def test_the_text_of_a_workflow_named_alone_stays_narrowed_to_it(record: Path) -> None:
    assert run(record, "terms", "order-to-cash") == (
        "project (1)\n  order-to-cash  the order-to-cash  (workflow)\n"
    )


def test_the_json_of_a_workflow_named_alone_stays_narrowed_to_it(record: Path) -> None:
    held = json.loads(run(record, "terms", "order-to-cash", "--format", "json"))
    assert [each["name"] for each in held] == ["order-to-cash"]
