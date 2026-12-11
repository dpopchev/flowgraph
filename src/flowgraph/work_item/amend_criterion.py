"""The rewrite of the criterion of a work item by an amendment, part by part."""

from collections.abc import Mapping
from typing import Protocol, assert_never

from flowgraph.criterion import (
    STATES,
    Answer,
    Cases,
    Chosen,
    Comparison,
    Criterion,
    Defect,
    Failing,
    Hypothesis,
    Reproduced,
    Rules,
    Scenario,
    make_cases,
    make_defect,
    make_failing,
    make_hypothesis,
    make_reproduced,
    make_rules,
    make_scenario,
)


class CriterionParts(Protocol):
    """The parts of an amendment that name a part of a criterion, each its new text or None."""

    @property
    def given(self) -> str | None: ...
    @property
    def when(self) -> str | None: ...
    @property
    def then(self) -> str | None: ...
    @property
    def rules(self) -> tuple[str, ...] | None: ...
    @property
    def cases(self) -> tuple[tuple[str, str], ...] | None: ...
    @property
    def observed(self) -> str | None: ...
    @property
    def expected(self) -> str | None: ...
    @property
    def steps(self) -> str | None: ...
    @property
    def seen_on(self) -> str | None: ...
    @property
    def hypothesis(self) -> str | None: ...
    @property
    def test(self) -> str | None: ...


# The parts of an amendment that belong to each form of criterion a work item in Backlog states.
PARTS: Mapping[tuple[type[Criterion], ...], tuple[str, ...]] = {
    (Scenario, Rules, Cases): ("given", "when", "then"),
    (Defect, Reproduced, Failing): ("observed", "expected", "steps", "seen_on"),
    (Failing,): ("test",),
    (Hypothesis, Comparison): ("hypothesis",),
}


class NoSuchPartError(ValueError):
    """An amendment that names a part the criterion of the work item does not have."""


def kept[Part](new: Part | None, was: Part) -> Part:
    """The new value of a part, or the one it had when the amendment does not name it."""
    return was if new is None else new


def listed(parts: tuple[str, ...]) -> str:
    """The parts as a refusal lists them: `given, when or then`."""
    *first, last = parts
    return f"{', '.join(first)} or {last}" if first else last


def _then_amended(was: Scenario | Rules | Cases, amendment: CriterionParts) -> Criterion:
    """The criterion of a Story or an Upkeep with its given, when and Then rewritten as named.

    The Then stays in the form it had unless the amendment gives one state, rules or cases.
    """
    given = kept(amendment.given, was.given)
    when = kept(amendment.when, was.when)
    if amendment.then is not None:
        return make_scenario(given, when, amendment.then)
    if amendment.rules is not None:
        return make_rules(given, when, amendment.rules)
    if amendment.cases is not None:
        return make_cases(given, when, amendment.cases)
    match was:
        case Scenario():
            return make_scenario(given, when, was.then)
        case Rules():
            return make_rules(given, when, was.rules)
        case Cases():
            return make_cases(given, when, [(each.input, each.output) for each in was.cases])
        case _ as unreachable:
            assert_never(unreachable)


def amended_criterion(named: str, was: Criterion, amendment: CriterionParts) -> Criterion:
    """The criterion with the parts the amendment names rewritten.

    Rules and Cases keep theirs when the given or the when is rewritten, and turn back into one
    state when the then is; a comparison turns into a question when the hypothesis is. Raises
    NoSuchPartError when it names a part of another form of criterion or the criterion is
    answered, and EmptyPartError when a part is blank.
    """
    for form, parts in PARTS.items():
        foreign = not isinstance(was, form)
        if foreign and any(getattr(amendment, part) is not None for part in parts):
            raise NoSuchPartError(f"{named} has no {listed(parts)}: it states {STATES[type(was)]}")
    if not isinstance(was, Scenario | Rules | Cases):
        stated = tuple(part for part in ("rules", "cases") if getattr(amendment, part) is not None)
        if stated:
            raise NoSuchPartError(f"{named} has no {listed(stated)}: it states {STATES[type(was)]}")
    match was:
        case Scenario() | Rules() | Cases():
            return _then_amended(was, amendment)
        case Defect():
            observed = kept(amendment.observed, was.observed)
            expected = kept(amendment.expected, was.expected)
            if amendment.steps is None and amendment.seen_on is None:
                return make_defect(observed, expected)
            if amendment.steps is None or amendment.seen_on is None:
                raise NoSuchPartError(
                    f"{named} was filed without steps and seen on: "
                    "amend --steps and --seen-on together"
                )
            return make_reproduced(observed, expected, amendment.steps, amendment.seen_on)
        case Reproduced():
            return make_reproduced(
                kept(amendment.observed, was.observed),
                kept(amendment.expected, was.expected),
                kept(amendment.steps, was.steps),
                kept(amendment.seen_on, was.seen_on),
            )
        case Failing():
            if amendment.steps is not None:
                raise NoSuchPartError(f"{named} has no steps: it states {STATES[Failing]}")
            return make_failing(
                kept(amendment.observed, was.observed),
                kept(amendment.expected, was.expected),
                kept(amendment.test, was.test),
                kept(amendment.seen_on, was.seen_on),
            )
        case Hypothesis():
            return make_hypothesis(kept(amendment.hypothesis, was.question))
        case Comparison():
            if amendment.hypothesis is None:
                return was
            return make_hypothesis(amendment.hypothesis)
        case Answer() | Chosen():
            raise NoSuchPartError(f"{named} is answered: its hypothesis is not amended")
        case _ as unreachable:
            assert_never(unreachable)
