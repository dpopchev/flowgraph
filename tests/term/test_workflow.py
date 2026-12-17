"""The order of the activities of a workflow: a pure read of plain data, apart from the store."""

from dataclasses import replace
from datetime import UTC, datetime, timedelta

import pytest

from flowgraph.term import Term, make_term
from flowgraph.term.category import Category
from flowgraph.term.workflow import Activity, activities, in_order

pytestmark = pytest.mark.model

ADDED = datetime(2026, 1, 1, tzinfo=UTC)
PLACE, PAY, SHIP = "place-order", "pay-order", "ship-order"
GIVEN = [PLACE, PAY, SHIP]
CHAIN = {(PLACE, PAY), (PAY, SHIP)}
WORKFLOW = ("order-to-cash",)


def term(
    name: str,
    minute: int,
    category: Category | None,
    part_of: tuple[str, ...] = (),
    *pairs: str,
) -> Term:
    """A term added that many minutes after the first, of that category, part of those terms."""
    relations = tuple(zip(pairs[::2], pairs[1::2], strict=True))
    made = make_term(name, f"the {name}", ADDED + timedelta(minutes=minute))
    return replace(made, category=category, part_of=part_of, relations=relations)


def record(*terms: Term) -> dict[str, Term]:
    """The terms by name."""
    return {each.name: each for each in terms}


ORDER_TO_CASH = record(
    term("order-to-cash", 0, Category.WORKFLOW),
    term(PLACE, 1, Category.ACTIVITY, WORKFLOW, "followed-by", PAY, "done-by", "customer"),
    term(PAY, 2, Category.ACTIVITY, WORKFLOW, "followed-by", SHIP, "done-by", "customer"),
    term(SHIP, 3, Category.ACTIVITY, WORKFLOW, "done-by", "warehouse"),
    term("customer", 4, Category.ACTOR),
    term("warehouse", 5, Category.ACTOR),
)


@pytest.mark.parametrize(
    ("names", "steps", "order"),
    [
        (GIVEN, CHAIN, [PLACE, PAY, SHIP]),
        (GIVEN, {(PAY, SHIP), (PLACE, PAY)}, [PLACE, PAY, SHIP]),
        ([*GIVEN, "quote"], CHAIN | {("quote", PAY)}, [PLACE, "quote", PAY, SHIP]),
        ([*GIVEN, "cancel"], CHAIN | {(PLACE, "cancel")}, [PLACE, PAY, SHIP, "cancel"]),
        (GIVEN, CHAIN | {(PAY, PLACE)}, [PLACE, PAY, SHIP]),
        ([PAY, PLACE, SHIP], CHAIN | {(PAY, PLACE)}, [PAY, PLACE, SHIP]),
        (GIVEN, CHAIN | {(SHIP, PLACE)}, [PLACE, PAY, SHIP]),
        (GIVEN, CHAIN | {(PAY, PAY)}, [PLACE, PAY, SHIP]),
        (["a", "b", "c"], {("a", "c"), ("c", "b"), ("b", "c")}, ["a", "c", "b"]),
        (["b", "c", "d", "e"], {("b", "c"), ("c", "b"), ("c", "d"), ("e", "d")}, list("ebcd")),
        (list("abcd"), {("a", "b"), ("b", "a"), ("b", "c"), ("c", "d"), ("d", "c")}, list("abcd")),
        (list("dcba"), {("a", "b"), ("b", "a"), ("c", "d"), ("d", "c")}, list("dcba")),
        ([*GIVEN, "audit"], CHAIN, [PLACE, PAY, SHIP, "audit"]),
        (["audit", *GIVEN], CHAIN, [PLACE, PAY, SHIP, "audit"]),
        (GIVEN, {(PLACE, PAY)}, [PLACE, PAY, SHIP]),
        ([SHIP, PAY, PLACE], set[tuple[str, str]](), [SHIP, PAY, PLACE]),
        (GIVEN, CHAIN | {(SHIP, "elsewhere"), ("elsewhere", PLACE)}, [PLACE, PAY, SHIP]),
    ],
    ids=[
        "one-start",
        "the-steps-in-any-order",
        "several-starts-the-first-added-first",
        "one-followed-by-two-the-first-added-first",
        "a-loop-with-no-start-from-the-first-added-not-the-first-by-name",
        "a-loop-with-no-start-from-the-first-added-when-it-is-first-by-name",
        "a-loop-back-to-the-start",
        "an-activity-followed-by-itself",
        "a-loop-entered-from-outside-it-where-it-is-entered",
        "a-loop-entered-from-outside-it-after-a-start",
        "two-loops-one-after-the-other",
        "two-loops-apart-the-first-added-first",
        "one-joined-to-none-comes-last",
        "one-joined-to-none-comes-last-when-added-first",
        "one-left-alone-by-the-steps-comes-last",
        "no-step-at-all-in-the-order-added",
        "a-step-out-of-the-workflow-joins-none",
    ],
)
def test_the_activities_come_in_order_each_once(
    names: list[str], steps: set[tuple[str, str]], order: list[str]
) -> None:
    assert in_order(names, steps) == order


def test_the_activities_of_the_given_are_each_with_who_does_it() -> None:
    assert activities("order-to-cash", ORDER_TO_CASH) == [
        Activity(PLACE, ("customer",), (PAY,), ()),
        Activity(PAY, ("customer",), (SHIP,), ()),
        Activity(SHIP, ("warehouse",), (), ()),
    ]


def test_an_activity_with_two_actors_holds_both_in_their_order() -> None:
    both = term(SHIP, 3, Category.ACTIVITY, WORKFLOW, "done-by", "warehouse", "done-by", "courier")
    held = activities("order-to-cash", {**ORDER_TO_CASH, SHIP: both})
    assert held[-1] == Activity(SHIP, ("warehouse", "courier"), (), ())


def test_a_loop_is_listed_from_the_activity_added_first() -> None:
    back = term(PAY, 2, Category.ACTIVITY, WORKFLOW, "followed-by", SHIP, "followed-by", PLACE)
    held = activities("order-to-cash", {**ORDER_TO_CASH, PAY: back})
    assert [each.name for each in held] == [PLACE, PAY, SHIP]


def test_two_activities_added_at_one_time_go_by_name_after_one_added_before() -> None:
    held = activities(
        "flow",
        record(
            term("flow", 0, Category.WORKFLOW),
            term("b", 2, Category.ACTIVITY, ("flow",)),
            term("a", 2, Category.ACTIVITY, ("flow",)),
            term("z", 1, Category.ACTIVITY, ("flow",)),
        ),
    )
    assert [each.name for each in held] == ["z", "a", "b"]


def test_a_step_back_is_told_from_a_step_on() -> None:
    steps = ("followed-by", SHIP, "followed-by", PAY, "followed-by", PLACE)
    looped = {**ORDER_TO_CASH, PAY: term(PAY, 2, Category.ACTIVITY, WORKFLOW, *steps)}
    assert activities("order-to-cash", looped)[1] == Activity(PAY, (), (SHIP,), (PLACE, PAY))


@pytest.mark.parametrize(
    "other",
    [
        term("audit", 6, None, WORKFLOW),
        term("customer", 4, Category.ACTOR, WORKFLOW),
        term("fulfil", 6, Category.WORKFLOW, WORKFLOW),
        term("audit", 6, Category.ACTIVITY, ("another",)),
    ],
    ids=["no-category", "an-actor", "a-workflow-in-the-workflow", "of-another-workflow"],
)
def test_a_term_that_is_no_activity_of_the_workflow_is_not_listed(other: Term) -> None:
    held = activities("order-to-cash", {**ORDER_TO_CASH, other.name: other})
    assert [each.name for each in held] == [PLACE, PAY, SHIP]


def test_an_activity_of_two_workflows_is_listed_in_each() -> None:
    both = term(SHIP, 3, Category.ACTIVITY, ("order-to-cash", "return"), "done-by", "warehouse")
    held = activities("return", {**ORDER_TO_CASH, SHIP: both})
    assert held == [Activity(SHIP, ("warehouse",), (), ())]


def test_an_activity_of_two_workflows_stays_in_the_first() -> None:
    both = term(SHIP, 3, Category.ACTIVITY, ("order-to-cash", "return"), "done-by", "warehouse")
    held = activities("order-to-cash", {**ORDER_TO_CASH, SHIP: both})
    assert [each.name for each in held] == [PLACE, PAY, SHIP]


def test_a_relation_of_another_name_is_no_step_and_no_actor() -> None:
    other = term(SHIP, 3, Category.ACTIVITY, WORKFLOW, "cancels", PLACE, "approved-by", "manager")
    held = activities("order-to-cash", {**ORDER_TO_CASH, SHIP: other})
    assert held[-1] == Activity(SHIP, (), (), ())


def test_a_workflow_with_no_activity_has_none() -> None:
    assert activities("customer", ORDER_TO_CASH) == []
