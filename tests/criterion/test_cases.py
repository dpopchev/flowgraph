"""The form Cases: a Given, a When and two cases or more in place of the one Then."""

from datetime import UTC, datetime

import pytest

from flowgraph.criterion import (
    Case,
    Cases,
    CasesError,
    Criterion,
    CriterionError,
    EmptyPartError,
    Scenario,
    criterion_parts,
    criterion_rules,
    make_cases,
    make_defect,
    make_scenario,
    run_line,
)
from flowgraph.story import make_story_id
from flowgraph.upkeep import make_upkeep_id
from flowgraph.work_item import Amendment, make_work_item
from flowgraph.work_item.amend_criterion import amended_criterion

pytestmark = pytest.mark.model

CREATED = datetime(2026, 1, 1, 12, 30, 15, tzinfo=UTC)
PAIRS = [("one input", "one output"), ("another input", "another output")]
CASES = make_cases("a state", "an action", PAIRS)


def test_cases_hold_the_given_the_when_and_each_case_in_order() -> None:
    assert (
        Cases(
            "a state",
            "an action",
            (Case("one input", "one output"), Case("another input", "another output")),
        )
        == CASES
    )


@pytest.mark.parametrize(
    ("given", "when", "part"),
    [(" ", "an action", "given"), ("a state", "", "when")],
    ids=["given", "when"],
)
def test_cases_with_a_blank_given_or_when_are_refused_naming_it(
    given: str, when: str, part: str
) -> None:
    with pytest.raises(EmptyPartError, match=rf"^{part} is empty$"):
        make_cases(given, when, PAIRS)


@pytest.mark.parametrize(
    ("pairs", "part"),
    [
        ([("one input", "one output"), (" ", "another output")], "case 2 input"),
        ([("one input", "\n"), ("another input", "another output")], "case 1 output"),
    ],
    ids=["input", "output"],
)
def test_a_blank_input_or_output_is_refused_naming_its_case(
    pairs: list[tuple[str, str]], part: str
) -> None:
    with pytest.raises(EmptyPartError, match=rf"^{part} is empty$"):
        make_cases("a state", "an action", pairs)


@pytest.mark.parametrize(
    "pairs",
    [
        [("one\ninput", "one output"), ("another input", "another output")],
        [("one input", "one output"), ("another input", "another\noutput")],
    ],
    ids=["input", "output"],
)
def test_an_input_or_output_of_several_lines_is_refused(pairs: list[tuple[str, str]]) -> None:
    with pytest.raises(CasesError, match=r"one line$"):
        make_cases("a state", "an action", pairs)


def test_one_case_alone_is_refused() -> None:
    with pytest.raises(CasesError, match=r"^a Then stated in cases takes 2 cases or more, not 1$"):
        make_cases("a state", "an action", PAIRS[:1])


def test_the_parts_of_cases_are_its_given_and_its_when() -> None:
    assert criterion_parts(CASES) == {"given": "a state", "when": "an action"}


def test_the_rules_of_cases_are_none() -> None:
    assert criterion_rules(CASES) == []


@pytest.mark.parametrize(
    "criterion",
    [make_scenario("a state", "an action", "another"), make_defect("it fails", "it works")],
    ids=["scenario", "defect"],
)
def test_every_other_form_has_no_cases(criterion: Criterion) -> None:
    assert not isinstance(criterion, Cases)


def test_the_run_line_of_cases_is_the_warning_line() -> None:
    assert run_line(CASES) == (
        "[WARN] not implemented yet: the run line of a Then stated in cases\n"
    )


def test_an_amended_given_keeps_the_cases() -> None:
    amended = amended_criterion("S-0001", CASES, Amendment(given="a new state"))
    assert amended == Cases("a new state", "an action", CASES.cases)


def test_an_amended_then_turns_cases_back_into_one_state() -> None:
    amended = amended_criterion("S-0001", CASES, Amendment(then="another state"))
    assert amended == Scenario("a state", "an action", "another state")


def test_a_story_takes_cases() -> None:
    item = make_work_item(make_story_id(1), "a title", CASES, "", CREATED)
    assert item.criterion == CASES


def test_an_upkeep_refuses_cases() -> None:
    with pytest.raises(CriterionError, match=r"^an Upkeep states a Given / When / Then, not "):
        make_work_item(make_upkeep_id(1), "a title", CASES, "", CREATED)
