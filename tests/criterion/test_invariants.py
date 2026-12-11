"""The form Invariants: a Given, a When and two invariants or more in place of the one Then."""

from datetime import UTC, datetime

import pytest

from flowgraph.criterion import (
    Criterion,
    EmptyPartError,
    Invariants,
    InvariantsError,
    Scenario,
    criterion_invariants,
    criterion_parts,
    make_defect,
    make_invariants,
    make_scenario,
    not_implemented,
    run_line,
)
from flowgraph.story import make_story_id
from flowgraph.upkeep import make_upkeep_id
from flowgraph.work_item import Amendment, make_work_item
from flowgraph.work_item.amend_criterion import amended_criterion

pytestmark = pytest.mark.model

CREATED = datetime(2026, 1, 1, 12, 30, 15, tzinfo=UTC)
INVARIANTS = make_invariants("a state", "an action", ["one invariant", "another invariant"])


def test_invariants_hold_the_given_the_when_and_each_invariant_in_order() -> None:
    assert make_invariants(
        "a state", "an action", ["one invariant", "another invariant"]
    ) == Invariants("a state", "an action", ("one invariant", "another invariant"))


@pytest.mark.parametrize(
    ("given", "when", "part"),
    [(" ", "an action", "given"), ("a state", "", "when")],
    ids=["given", "when"],
)
def test_invariants_with_a_blank_given_or_when_are_refused_naming_it(
    given: str, when: str, part: str
) -> None:
    with pytest.raises(EmptyPartError, match=rf"^{part} is empty$"):
        make_invariants(given, when, ["one invariant", "another invariant"])


def test_a_blank_invariant_is_refused_naming_its_number() -> None:
    with pytest.raises(EmptyPartError, match=r"^invariant 2 is empty$"):
        make_invariants("a state", "an action", ["one invariant", " \n"])


def test_one_invariant_alone_is_refused() -> None:
    with pytest.raises(
        InvariantsError,
        match=r"^a Then stated in invariants takes 2 invariants or more, not 1$",
    ):
        make_invariants("a state", "an action", ["one invariant"])


def test_the_warning_of_what_is_not_implemented_names_it() -> None:
    assert not_implemented("a thing") == "[WARN] not implemented yet: a thing"


def test_the_parts_of_invariants_are_its_given_and_its_when() -> None:
    assert criterion_parts(INVARIANTS) == {"given": "a state", "when": "an action"}


def test_the_invariants_of_invariants_are_listed_in_order() -> None:
    assert criterion_invariants(INVARIANTS) == ["one invariant", "another invariant"]


@pytest.mark.parametrize(
    "criterion",
    [make_scenario("a state", "an action", "another"), make_defect("it fails", "it works")],
    ids=["scenario", "defect"],
)
def test_every_other_form_has_no_invariants(criterion: Criterion) -> None:
    assert criterion_invariants(criterion) == []


def test_the_run_line_of_invariants_is_one_line_per_invariant() -> None:
    assert (
        run_line(INVARIANTS)
        == "run: an action -> one invariant\nrun: an action -> another invariant\n"
    )


def test_an_amended_given_keeps_the_invariants() -> None:
    amended = amended_criterion("S-0001", INVARIANTS, Amendment(given="a new state"))
    assert amended == Invariants("a new state", "an action", ("one invariant", "another invariant"))


def test_an_amended_then_turns_invariants_back_into_one_state() -> None:
    amended = amended_criterion("S-0001", INVARIANTS, Amendment(then="another state"))
    assert amended == Scenario("a state", "an action", "another state")


def test_a_story_takes_invariants() -> None:
    item = make_work_item(make_story_id(1), "a title", INVARIANTS, "", CREATED)
    assert item.criterion == INVARIANTS


def test_an_upkeep_takes_invariants() -> None:
    item = make_work_item(make_upkeep_id(1), "a title", INVARIANTS, "", CREATED)
    assert item.criterion == INVARIANTS
