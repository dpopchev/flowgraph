"""The criterion as the completion of its work item leaves it: answered by a decision or kept."""

from typing import assert_never

from flowgraph.criterion.blank import said
from flowgraph.criterion.cases import Cases
from flowgraph.criterion.comparison import Chosen, Comparison, options_listed
from flowgraph.criterion.failing import Failing
from flowgraph.criterion.hazard import (
    ANSWERS_LISTED,
    AnsweredHazard,
    Hazard,
    RiskAnswer,
    answered_hazard,
)
from flowgraph.criterion.invariants import Invariants
from flowgraph.criterion.model import (
    STATES,
    Answer,
    Criterion,
    Decision,
    DecisionError,
    Defect,
    Hypothesis,
    Reply,
    Reproduced,
    Scenario,
)
from flowgraph.criterion.part import CriterionPart


def settled_criterion(criterion: Criterion, decision: Decision | None, named: str) -> Criterion:
    """The criterion as the completion of its work item leaves it, for the item of that name.

    A hypothesis is answered by the decision and its yes or no, a comparison by the decision and
    the one of its options given as the answer, a hazard by the decision and one of the answers of
    a Risk; every other criterion stays as it is. Raises DecisionError when a hypothesis, a
    comparison or a hazard is given no decision, a comparison or a hazard is given no answer or
    an answer that is none of its options or of the answers of a Risk, or another criterion is
    given a decision, and EmptyPartError when the decision is blank.
    """
    match criterion:
        case Hypothesis():
            given = _decided(criterion, decision, named)
            text = said(CriterionPart.DECISION, given.text)
            try:
                reply = Reply(given.answer)
            except ValueError:
                raise DecisionError(f"{named} is completed with its answer: yes or no") from None
            return Answer(criterion.question, text, reply)
        case Comparison():
            given = _decided(criterion, decision, named)
            text = said(CriterionPart.DECISION, given.text)
            match given.answer:
                case str() as word if word in criterion.options:
                    return Chosen(criterion.options, criterion.measures, text, word)
                case _:
                    listed = options_listed(criterion.options)
                    raise DecisionError(
                        f"{named} is completed with one of its options as its answer: {listed}"
                    )
        case Hazard():
            given = _decided(criterion, decision, named)
            try:
                word = RiskAnswer(given.answer)
            except ValueError:
                raise DecisionError(
                    f"{named} is completed with its answer: {ANSWERS_LISTED}"
                ) from None
            return answered_hazard(criterion, given.text, word)
        case (
            Scenario()
            | Invariants()
            | Cases()
            | Defect()
            | Reproduced()
            | Failing()
            | Answer()
            | Chosen()
            | AnsweredHazard()
        ):
            if decision is not None:
                raise DecisionError(
                    f"{named} takes no decision: only a Spike or a Risk is completed with one"
                )
            return criterion
        case _ as unreachable:
            assert_never(unreachable)


def _decided(
    criterion: Hypothesis | Comparison | Hazard, decision: Decision | None, named: str
) -> Decision:
    """The decision given to the criterion of that Spike or Risk; raises DecisionError if none."""
    if decision is None:
        stated = STATES[type(criterion)]
        raise DecisionError(f"{named} is completed with its decision: it states {stated}")
    return decision
