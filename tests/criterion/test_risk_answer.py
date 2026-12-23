"""The answered form of a Risk: its hazard, its decision and one of four answers."""

import pytest

from flowgraph.criterion import (
    AnsweredHazard,
    Decision,
    DecisionError,
    EmptyPartError,
    RiskAnswer,
    criterion_parts,
    make_decision,
    make_hazard,
    settled_criterion,
)
from flowgraph.held.criterion_file import AnsweredHazardFile
from flowgraph.held.file import criterion_held, criterion_primitives, decision_held

pytestmark = pytest.mark.model

HAZARD = make_hazard("df shows 95%", "writes fail", "watch the disk")
LISTED = "resolved, mitigated, accepted or occurred"


@pytest.mark.parametrize("word", ["resolved", "mitigated", "accepted", "occurred"])
def test_a_hazard_is_settled_by_its_decision_and_the_answer_given(word: str) -> None:
    assert settled_criterion(HAZARD, make_decision("it is kept", word), "R-0001") == AnsweredHazard(
        "df shows 95%", "writes fail", "watch the disk", "it is kept", RiskAnswer(word)
    )


@pytest.mark.parametrize("answer", [None, "maybe", "Accepted"], ids=["none", "other", "case"])
def test_a_hazard_given_no_answer_or_another_word_is_refused_listing_the_four(
    answer: str | None,
) -> None:
    with pytest.raises(DecisionError, match=rf"^R-0001 is completed with its answer: {LISTED}$"):
        settled_criterion(HAZARD, make_decision("it is kept", answer), "R-0001")


def test_a_hazard_given_no_decision_is_refused_naming_what_it_states() -> None:
    with pytest.raises(
        DecisionError,
        match=r"^R-0001 is completed with its decision: it states a trigger and an impact$",
    ):
        settled_criterion(HAZARD, None, "R-0001")


def test_a_blank_decision_of_a_hazard_is_refused() -> None:
    with pytest.raises(EmptyPartError, match=r"^decision is empty$"):
        settled_criterion(HAZARD, Decision(" ", "accepted"), "R-0001")


def test_an_answered_risk_takes_no_second_decision() -> None:
    answered = settled_criterion(HAZARD, make_decision("it is kept", "accepted"), "R-0001")
    with pytest.raises(DecisionError, match=r"^R-0001 takes no decision"):
        settled_criterion(answered, make_decision("again", "resolved"), "R-0001")


def test_an_answered_risk_states_its_hazard_its_decision_and_its_answer_by_name() -> None:
    answered = settled_criterion(HAZARD, make_decision("it is kept", "accepted"), "R-0001")
    assert criterion_parts(answered) == {
        "trigger": "df shows 95%",
        "impact": "writes fail",
        "response": "watch the disk",
        "decision": "it is kept",
        "answer": "accepted",
    }


def test_the_table_of_an_answered_risk_is_read_back_as_its_hazard_and_its_decision() -> None:
    answered = settled_criterion(HAZARD, make_decision("it is kept", "mitigated"), "R-0001")
    held = AnsweredHazardFile.model_validate(criterion_primitives(answered))
    assert (criterion_held(held), decision_held(held)) == (
        HAZARD,
        Decision("it is kept", "mitigated"),
    )
