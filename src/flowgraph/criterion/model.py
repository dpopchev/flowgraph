"""What a work item states and proves: the criterion its kind takes, and its commit or none."""

from collections.abc import Mapping
from dataclasses import dataclass
from typing import Literal, assert_never

from flowgraph.criterion.blank import said
from flowgraph.criterion.cases import Cases
from flowgraph.criterion.failing import Failing
from flowgraph.criterion.rules import Rules


@dataclass(frozen=True)
class Scenario:
    """The one criterion of a work item: the initial state, the action and the expected state."""

    given: str
    when: str
    then: str


@dataclass(frozen=True)
class Defect:
    """The one criterion of a Bug: what is observed, and what is expected instead."""

    observed: str
    expected: str


@dataclass(frozen=True)
class Reproduced:
    """The criterion of a Bug filed with its steps: observed, expected, the steps that reproduce
    it and what it was seen on."""

    observed: str
    expected: str
    steps: str
    seen_on: str


@dataclass(frozen=True)
class Hypothesis:
    """The one criterion of a Spike: a question to answer."""

    question: str


# The answer to a hypothesis.
Reply = Literal["yes", "no"]


@dataclass(frozen=True)
class NoReply:
    """A decision given without its yes or no: none is a value of the answer, not a missing one."""


# The one value of no reply.
NO_REPLY = NoReply()

# The yes or no of a decision or of a completed Spike, or none: one completed before the
# answer was taken holds none.
Replied = Reply | NoReply


@dataclass(frozen=True)
class Decision:
    """What completes a Spike: the decision, and the yes or no of its hypothesis.

    The answer is the word given, NO_REPLY when none is; a completion refuses any word but yes or
    no. It may be about terms and govern files, which its line keeps.
    """

    text: str
    answer: str | NoReply
    about: tuple[str, ...] = ()
    governs: tuple[str, ...] = ()


@dataclass(frozen=True)
class Answer:
    """The criterion of a completed Spike: its hypothesis, its decision and the yes or no.

    A Spike completed before the answer was taken holds none.
    """

    question: str
    decision: str
    answer: Replied = NO_REPLY


# The criterion of a work item: the one its kind takes, a hypothesis answered once completed.
Criterion = Scenario | Rules | Cases | Defect | Reproduced | Failing | Hypothesis | Answer

# The criterion of a work item not completed: the one its kind takes, never yet answered.
OpenCriterion = Scenario | Rules | Cases | Defect | Reproduced | Failing | Hypothesis

# What a criterion of each form states, as a refusal words it.
STATES: Mapping[type[Criterion], str] = {
    Scenario: "a Given / When / Then",
    Rules: "a Given / When and its rules",
    Cases: "a Given / When and its cases",
    Defect: "what is observed and expected",
    Reproduced: "what is observed and expected, its steps and what it was seen on",
    Failing: "what is observed and expected, the id of its test and what it was seen on",
    Hypothesis: "a hypothesis",
    Answer: "a hypothesis and its decision",
}


class CriterionError(ValueError):
    """A criterion of another form than the one a kind of work item takes."""


class DecisionError(ValueError):
    """A hypothesis completed without its decision, or a decision given where none answers."""


def make_scenario(given: str, when: str, then: str) -> Scenario:
    """The criterion of a work item.

    Raises EmptyPartError naming the first part that is blank.
    """
    return Scenario(said("given", given), said("when", when), said("then", then))


def make_defect(observed: str, expected: str) -> Defect:
    """The criterion of a Bug.

    Raises EmptyPartError naming the first part that is blank.
    """
    return Defect(said("observed", observed), said("expected", expected))


def make_reproduced(observed: str, expected: str, steps: str, seen_on: str) -> Reproduced:
    """The criterion of a Bug filed with its steps.

    Raises EmptyPartError naming the first part that is blank.
    """
    return Reproduced(
        said("observed", observed),
        said("expected", expected),
        said("steps", steps),
        said("seen_on", seen_on),
    )


def make_hypothesis(question: str) -> Hypothesis:
    """The criterion of a Spike; raises EmptyPartError when the question is blank."""
    return Hypothesis(said("hypothesis", question))


def make_decision(
    text: str | None,
    answer: str | None,
    about: tuple[str, ...] = (),
    governs: tuple[str, ...] = (),
) -> Decision | None:
    """The decision a completion is given, none when neither the text nor the answer is.

    It is about the terms and governs the files given. Raises DecisionError when an answer, a
    term or a file is given without its decision.
    """
    if text is None:
        if answer is not None:
            raise DecisionError("an answer is given beside its decision")
        if about or governs:
            raise DecisionError("a term or a file is given beside its decision")
        return None
    return Decision(text, NO_REPLY if answer is None else answer, about, governs)


def answered_before(question: str, decision: str) -> Answer:
    """The criterion of a Spike completed before its answer was taken: the decision alone.

    Raises EmptyPartError when the decision is blank.
    """
    return Answer(question, said("decision", decision))


def settled(criterion: Criterion, decision: Decision | None, named: str) -> Criterion:
    """The criterion as the completion of its work item leaves it, for the item of that name.

    A hypothesis is answered by the decision and its yes or no; every other criterion stays as
    it is. Raises DecisionError when a hypothesis is given no decision or no answer, or another
    criterion is given a decision, and EmptyPartError when the decision is blank.
    """
    match criterion:
        case Hypothesis():
            if decision is None:
                stated = STATES[Hypothesis]
                raise DecisionError(f"{named} is completed with its decision: it states {stated}")
            text = said("decision", decision.text)
            match decision.answer:
                case "yes" | "no" as reply:
                    return Answer(criterion.question, text, reply)
                case _:
                    raise DecisionError(f"{named} is completed with its answer: yes or no")
        case Scenario() | Rules() | Cases() | Defect() | Reproduced() | Failing() | Answer():
            if decision is not None:
                raise DecisionError(
                    f"{named} takes no decision: only a Spike is completed with one"
                )
            return criterion
        case _ as unreachable:
            assert_never(unreachable)


def criterion_parts(criterion: Criterion) -> dict[str, str]:
    """The parts of the criterion by name, in the order they are stated."""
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
        case _ as unreachable:
            assert_never(unreachable)


def criterion_rules(criterion: Criterion) -> list[str]:
    """The rules of a Then stated in rules, in order; none for every other form."""
    match criterion:
        case Rules():
            return list(criterion.rules)
        case Scenario() | Cases() | Defect() | Reproduced() | Failing() | Hypothesis() | Answer():
            return []
        case _ as unreachable:
            assert_never(unreachable)
