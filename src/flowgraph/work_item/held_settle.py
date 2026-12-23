"""The criterion the file of a completed work item holds, settled as its move would leave it."""

from flowgraph.criterion import (
    Criterion,
    Decision,
    Hypothesis,
    NoReply,
    answered_before,
    settled_criterion,
)


def settled_criterion_as_held(
    criterion: Criterion, decision: Decision | None, named: str
) -> Criterion:
    """The criterion the file of a completed item holds.

    A hypothesis whose decision has no yes or no was answered before it was taken; any other is
    left as settled leaves it.
    """
    match criterion, decision:
        case Hypothesis(), Decision(answer=NoReply()):
            return answered_before(criterion.question, decision.text)
        case _:
            return settled_criterion(criterion, decision, named)
