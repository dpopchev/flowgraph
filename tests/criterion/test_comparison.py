"""The form Comparison: the hypothesis of a Spike as options compared on measures."""

from datetime import UTC, datetime

import pytest

from flowgraph.criterion import (
    NO_COMMIT,
    Chosen,
    Comparison,
    ComparisonError,
    Criterion,
    DecisionError,
    EmptyPartError,
    Hypothesis,
    criterion_compared,
    criterion_invariants,
    criterion_parts,
    make_comparison,
    make_decision,
    make_hypothesis,
    make_scenario,
    run_line,
    settled_criterion,
)
from flowgraph.spike import make_spike, make_spike_id
from flowgraph.task import make_task, make_task_id
from flowgraph.work_item import (
    Amendment,
    append_task,
    completed_work_item,
    started_work_item,
    verified_work_item,
    with_completed_task,
    with_started_task,
)
from flowgraph.work_item.amend_criterion import NoSuchPartError, amended_criterion
from flowgraph.work_item.verification import NotVerifiableError

pytestmark = pytest.mark.model

CREATED = datetime(2026, 1, 1, 12, 30, 15, tzinfo=UTC)
COMPARISON = make_comparison(["one way", "another way"], ["its cost"])
NAMED_OPTIONS = (
    r"^Q-0001 is completed with one of its options as its answer: "
    r'"one way", "another way"$'
)
CHOSEN = Chosen(("one way", "another way"), ("its cost",), "take one way", "one way")
TASK = make_task(make_task_id(1), "a task title", "an output", "", CREATED)


def test_a_comparison_holds_its_options_and_its_measures_in_order() -> None:
    assert make_comparison(["one way", "another way"], ["its cost", "its speed"]) == Comparison(
        ("one way", "another way"), ("its cost", "its speed")
    )


@pytest.mark.parametrize(
    ("options", "measures", "part"),
    [
        (["one way", " "], ["its cost"], "option 2"),
        (["one way", "another way"], ["\n"], "measure 1"),
    ],
    ids=["option", "measure"],
)
def test_a_blank_part_is_refused_naming_its_number(
    options: list[str], measures: list[str], part: str
) -> None:
    with pytest.raises(EmptyPartError, match=rf"^{part} is empty$"):
        make_comparison(options, measures)


@pytest.mark.parametrize(
    ("options", "measures", "part"),
    [
        (["one\nway", "another way"], ["its cost"], "option 1"),
        (["one way", "another way"], ["its\ncost"], "measure 1"),
    ],
    ids=["option", "measure"],
)
def test_a_part_of_several_lines_is_refused_naming_its_number(
    options: list[str], measures: list[str], part: str
) -> None:
    with pytest.raises(ComparisonError, match=rf"^{part} takes one line$"):
        make_comparison(options, measures)


def test_an_option_given_twice_is_refused() -> None:
    with pytest.raises(ComparisonError, match=r"^option 2 repeats option 1: 'one way'$"):
        make_comparison(["one way", "one way"], ["its cost"])


def test_one_option_alone_is_refused() -> None:
    with pytest.raises(ComparisonError, match=r"^a comparison takes 2 options or more, not 1$"):
        make_comparison(["one way"], ["its cost"])


def test_no_measure_is_refused() -> None:
    with pytest.raises(ComparisonError, match=r"^a comparison takes 1 measure or more, not 0$"):
        make_comparison(["one way", "another way"], [])


def test_a_spike_takes_a_comparison() -> None:
    assert make_spike(make_spike_id(1), "a title", COMPARISON, "", CREATED).criterion == COMPARISON


@pytest.mark.parametrize("answer", ["one way", "another way"])
def test_settled_chooses_the_option_given_as_the_answer(answer: str) -> None:
    decision = make_decision("take it", answer)
    assert settled_criterion(COMPARISON, decision, "Q-0001") == Chosen(
        ("one way", "another way"), ("its cost",), "take it", answer
    )


def test_settled_refuses_a_word_that_is_no_option_naming_the_options() -> None:
    with pytest.raises(
        DecisionError,
        match=NAMED_OPTIONS,
    ):
        settled_criterion(COMPARISON, make_decision("take it", "no option of it"), "Q-0001")


def test_settled_refuses_a_comparison_without_its_decision() -> None:
    with pytest.raises(
        DecisionError,
        match=r"^Q-0001 is completed with its decision: it states options compared on measures$",
    ):
        settled_criterion(COMPARISON, None, "Q-0001")


def test_settled_refuses_a_comparison_without_its_answer() -> None:
    with pytest.raises(
        DecisionError,
        match=NAMED_OPTIONS,
    ):
        settled_criterion(COMPARISON, make_decision("take it", None), "Q-0001")


def test_a_chosen_comparison_takes_no_second_decision() -> None:
    with pytest.raises(DecisionError, match=r"^Q-0001 takes no decision"):
        settled_criterion(CHOSEN, make_decision("take it", "one way"), "Q-0001")


def test_a_comparison_has_no_parts_of_one_line() -> None:
    assert criterion_parts(COMPARISON) == {}


def test_a_chosen_comparison_has_its_decision_and_its_answer() -> None:
    assert criterion_parts(CHOSEN) == {"decision": "take one way", "answer": "one way"}


@pytest.mark.parametrize("criterion", [COMPARISON, CHOSEN], ids=["comparison", "chosen"])
def test_the_compared_of_a_comparison_are_its_options_and_measures(criterion: Criterion) -> None:
    assert criterion_compared(criterion) == {
        "options": ["one way", "another way"],
        "measures": ["its cost"],
    }


@pytest.mark.parametrize(
    "criterion",
    [make_scenario("a state", "an action", "another"), make_hypothesis("is it so?")],
    ids=["scenario", "hypothesis"],
)
def test_every_other_form_has_nothing_compared(criterion: Criterion) -> None:
    assert criterion_compared(criterion) == {}


@pytest.mark.parametrize("criterion", [COMPARISON, CHOSEN], ids=["comparison", "chosen"])
def test_a_comparison_has_no_invariants(criterion: Criterion) -> None:
    assert criterion_invariants(criterion) == []


@pytest.mark.parametrize("criterion", [COMPARISON, CHOSEN], ids=["comparison", "chosen"])
def test_a_comparison_has_no_run_line(criterion: Criterion) -> None:
    assert run_line(criterion) == ""


def test_an_amended_hypothesis_turns_a_comparison_into_a_question() -> None:
    amended = amended_criterion("Q-0001", COMPARISON, Amendment(hypothesis="is it so?"))
    assert amended == Hypothesis("is it so?")


def test_an_amendment_of_nothing_keeps_the_comparison() -> None:
    assert amended_criterion("Q-0001", COMPARISON, Amendment()) == COMPARISON


def test_an_amended_given_of_a_comparison_is_refused() -> None:
    with pytest.raises(
        NoSuchPartError,
        match=r"^Q-0001 has no given, when or then: it states options compared on measures$",
    ):
        amended_criterion("Q-0001", COMPARISON, Amendment(given="a state"))


def test_a_chosen_comparison_is_not_amended() -> None:
    with pytest.raises(
        NoSuchPartError, match=r"^Q-0001 is answered: its hypothesis is not amended$"
    ):
        amended_criterion("Q-0001", CHOSEN, Amendment())


def test_a_completed_spike_of_options_is_not_verified() -> None:
    made = make_spike(make_spike_id(1), "a title", COMPARISON, "", CREATED)
    begun = with_started_task(
        started_work_item(append_task(made, TASK), CREATED), make_task_id(1), CREATED
    )
    done = completed_work_item(
        with_completed_task(begun, make_task_id(1), CREATED, NO_COMMIT),
        CREATED,
        NO_COMMIT,
        make_decision("take it", "one way"),
    )
    with pytest.raises(NotVerifiableError, match=r"^Q-0001 is a Spike: "):
        verified_work_item(done, "it ran", CREATED)
