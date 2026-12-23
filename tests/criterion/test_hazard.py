"""The form Hazard: the trigger, the impact and the response of a Risk."""

import pytest

from flowgraph.criterion import (
    DecisionError,
    EmptyPartError,
    Hazard,
    criterion_compared,
    criterion_invariants,
    criterion_parts,
    make_hazard,
    run_line,
    settled_criterion,
)

pytestmark = pytest.mark.model

BARE = make_hazard("it exits non-zero", "two hours")


def test_a_hazard_with_no_response_holds_an_empty_one() -> None:
    assert Hazard("it exits non-zero", "two hours", "") == BARE


@pytest.mark.parametrize(
    ("parts", "named"),
    [((" ", "b", None), "trigger"), (("a", "", None), "impact"), (("a", "b", " "), "response")],
    ids=["trigger", "impact", "response"],
)
def test_a_blank_part_is_refused_naming_it(parts: tuple[str, str, str | None], named: str) -> None:
    with pytest.raises(EmptyPartError, match=rf"^{named} is empty$"):
        make_hazard(*parts)


def test_the_parts_of_a_hazard_name_no_response_for_none() -> None:
    assert criterion_parts(BARE) == {"trigger": "it exits non-zero", "impact": "two hours"}


def test_the_parts_of_a_hazard_end_with_its_response() -> None:
    assert criterion_parts(make_hazard("a", "b", "watch")) == {
        "trigger": "a",
        "impact": "b",
        "response": "watch",
    }


def test_a_hazard_states_no_invariant_and_compares_nothing_and_has_no_run_line() -> None:
    assert (criterion_invariants(BARE), criterion_compared(BARE), run_line(BARE)) == ([], {}, "")


def test_a_hazard_settled_with_no_decision_is_refused_naming_what_it_states() -> None:
    with pytest.raises(DecisionError, match=r"^R-0001 is completed with its decision: it states a"):
        settled_criterion(BARE, None, "R-0001")
