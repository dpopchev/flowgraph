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


def criterion_parts(criterion: Criterion) -> dict[str, str]:
    """The parts of one text of the criterion by name, in the order they are stated."""
    match criterion:
        case Scenario():
            return {"given": criterion.given, "when": criterion.when, "then": criterion.then}
        case Invariants() | Cases():
            return {"given": criterion.given, "when": criterion.when}
        case Defect():
            return {"observed": criterion.observed, "expected": criterion.expected}
        case Reproduced():
            return {
                "observed": criterion.observed,
                "expected": criterion.expected,
                "steps": criterion.steps,
                "seen_on": criterion.seen_on,
            }
        case Failing():
            return {
                "observed": criterion.observed,
                "expected": criterion.expected,
                "test": criterion.test,
                "seen_on": criterion.seen_on,
            }
        case Hypothesis():
            return {"hypothesis": criterion.question}
        case Answer():
            held = {"hypothesis": criterion.question, "decision": criterion.decision}
            if isinstance(criterion.answer, NoReply):
                return held
            return {**held, "answer": criterion.answer.value}
        case Comparison():
            return {}
        case Chosen():
            return {"decision": criterion.decision, "answer": criterion.answer}
        case Hazard():
            stated = {"trigger": criterion.trigger, "impact": criterion.impact}
            return {**stated, "response": criterion.response} if criterion.response else stated
        case AnsweredHazard():
            held = {"trigger": criterion.trigger, "impact": criterion.impact}
            planned = {"response": criterion.response} if criterion.response else {}
            return {
                **held,
                **planned,
                "decision": criterion.decision,
                "answer": criterion.answer.value,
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
            return {"options": list(criterion.options), "measures": list(criterion.measures)}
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
