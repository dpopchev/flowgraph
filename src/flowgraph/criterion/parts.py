"""The parts of a criterion by name, as a view and a file read them, one view per kind of part."""

from typing import assert_never

from flowgraph.criterion.cases import Cases
from flowgraph.criterion.comparison import UNCHECKED, Chosen, Comparison
from flowgraph.criterion.failing import Failing
from flowgraph.criterion.model import (
    Answer,
    Criterion,
    Defect,
    Hypothesis,
    NoReply,
    Reproduced,
    Scenario,
)
from flowgraph.criterion.rules import Rules
from flowgraph.criterion.warn import not_implemented


def criterion_parts(criterion: Criterion) -> dict[str, str]:
    """The parts of one text of the criterion by name, in the order they are stated."""
    match criterion:
        case Scenario():
            return {"given": criterion.given, "when": criterion.when, "then": criterion.then}
        case Rules() | Cases():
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
            return {**held, "answer": criterion.answer}
        case Comparison():
            return {}
        case Chosen():
            return {"decision": criterion.decision, "answer": criterion.answer}
        case _ as unreachable:
            assert_never(unreachable)


def criterion_rules(criterion: Criterion) -> list[str]:
    """The rules of a Then stated in rules, in order; none for every other form."""
    match criterion:
        case Rules():
            return list(criterion.rules)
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
            | Rules()
            | Cases()
            | Defect()
            | Reproduced()
            | Failing()
            | Hypothesis()
            | Answer()
        ):
            return {}
        case _ as unreachable:
            assert_never(unreachable)


def unchecked(criterion: Criterion) -> str:
    """The warning line, with its newline, of a Spike chosen by a word its options do not check;
    the empty text for every other criterion."""
    match criterion:
        case Chosen():
            return f"{not_implemented(UNCHECKED)}\n"
        case (
            Scenario()
            | Rules()
            | Cases()
            | Defect()
            | Reproduced()
            | Failing()
            | Hypothesis()
            | Answer()
            | Comparison()
        ):
            return ""
        case _ as unreachable:
            assert_never(unreachable)
