"""The parts of a criterion by name, as a view and a file read them, one view per kind of part."""

from typing import assert_never

from flowgraph.criterion.cases import Cases
from flowgraph.criterion.comparison import Chosen, Comparison
from flowgraph.criterion.failing import Failing
from flowgraph.criterion.hazard import AnsweredHazard, Hazard
from flowgraph.criterion.invariants import Invariants
from flowgraph.criterion.model import (
    Answer,
    Criterion,
    Defect,
    Hypothesis,
    NoReply,
    Reproduced,
    Scenario,
)
from flowgraph.criterion.part import CriterionPart


def criterion_parts(criterion: Criterion) -> dict[str, str]:
    """The parts of one text of the criterion by name, in the order they are stated."""
    match criterion:
        case Scenario():
            return {
                CriterionPart.GIVEN: criterion.given,
                CriterionPart.WHEN: criterion.when,
                CriterionPart.THEN: criterion.then,
            }
        case Invariants() | Cases():
            return {CriterionPart.GIVEN: criterion.given, CriterionPart.WHEN: criterion.when}
        case Defect():
            return {
                CriterionPart.OBSERVED: criterion.observed,
                CriterionPart.EXPECTED: criterion.expected,
            }
        case Reproduced():
            return {
                CriterionPart.OBSERVED: criterion.observed,
                CriterionPart.EXPECTED: criterion.expected,
                CriterionPart.STEPS: criterion.steps,
                CriterionPart.SEEN_ON: criterion.seen_on,
            }
        case Failing():
            return {
                CriterionPart.OBSERVED: criterion.observed,
                CriterionPart.EXPECTED: criterion.expected,
                CriterionPart.TEST: criterion.test,
                CriterionPart.SEEN_ON: criterion.seen_on,
            }
        case Hypothesis():
            return {CriterionPart.HYPOTHESIS: criterion.question}
        case Answer():
            held: dict[str, str] = {
                CriterionPart.HYPOTHESIS: criterion.question,
                CriterionPart.DECISION: criterion.decision,
            }
            if isinstance(criterion.answer, NoReply):
                return held
            return {**held, CriterionPart.ANSWER: criterion.answer.value}
        case Comparison():
            return {}
        case Chosen():
            return {
                CriterionPart.DECISION: criterion.decision,
                CriterionPart.ANSWER: criterion.answer,
            }
        case Hazard():
            stated: dict[str, str] = {
                CriterionPart.TRIGGER: criterion.trigger,
                CriterionPart.IMPACT: criterion.impact,
            }
            return (
                {**stated, CriterionPart.RESPONSE: criterion.response}
                if criterion.response
                else stated
            )
        case AnsweredHazard():
            held: dict[str, str] = {
                CriterionPart.TRIGGER: criterion.trigger,
                CriterionPart.IMPACT: criterion.impact,
            }
            planned: dict[str, str] = (
                {CriterionPart.RESPONSE: criterion.response} if criterion.response else {}
            )
            return {
                **held,
                **planned,
                CriterionPart.DECISION: criterion.decision,
                CriterionPart.ANSWER: criterion.answer.value,
            }
        case _ as unreachable:
            assert_never(unreachable)


def criterion_invariants(criterion: Criterion) -> list[str]:
    """The invariants of a Then stated in invariants, in order; none for every other form."""
    match criterion:
        case Invariants():
            return list(criterion.invariants)
        case (
            Scenario()
            | Cases()
            | Defect()
            | Reproduced()
            | Failing()
            | Hypothesis()
            | Answer()
            | Comparison()
            | Chosen()
            | Hazard()
            | AnsweredHazard()
        ):
            return []
        case _ as unreachable:
            assert_never(unreachable)


def criterion_compared(criterion: Criterion) -> dict[str, list[str]]:
    """The options and the measures of a Spike stated as a comparison by name, in order; none for
    every other form."""
    match criterion:
        case Comparison() | Chosen():
            return {
                CriterionPart.OPTIONS: list(criterion.options),
                CriterionPart.MEASURES: list(criterion.measures),
            }
        case (
            Scenario()
            | Invariants()
            | Cases()
            | Defect()
            | Reproduced()
            | Failing()
            | Hypothesis()
            | Answer()
            | Hazard()
            | AnsweredHazard()
        ):
            return {}
        case _ as unreachable:
            assert_never(unreachable)
