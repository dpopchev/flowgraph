"""The rewrite of the criterion of a work item by an amendment, part by part."""

from collections.abc import Mapping
from typing import Protocol, assert_never

from flowgraph.criterion import (
    STATES,
    Answer,
    AnsweredHazard,
    Cases,
    Chosen,
    Comparison,
    ComparisonError,
    Criterion,
    CriterionPart,
    Defect,
    Failing,
    Hazard,
    Hypothesis,
    Invariants,
    Reproduced,
    Scenario,
    make_cases,
    make_comparison,
    make_defect,
    make_failing,
    make_hazard,
    make_hypothesis,
    make_invariants,
    make_reproduced,
    make_scenario,
)
from flowgraph.criterion.seen_on import make_seen_on


class CriterionParts(Protocol):
    """The parts of an amendment that name a part of a criterion, each its new text or None."""

    @property
    def given(self) -> str | None: ...
    @property
    def when(self) -> str | None: ...
    @property
    def then(self) -> str | None: ...
    @property
    def invariants(self) -> tuple[str, ...] | None: ...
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
    def options(self) -> tuple[str, ...] | None: ...
    @property
    def measures(self) -> tuple[str, ...] | None: ...
    @property
    def test(self) -> str | None: ...
    @property
    def trigger(self) -> str | None: ...
    @property
    def impact(self) -> str | None: ...
    @property
    def response(self) -> str | None: ...


# The parts of an amendment that belong to each form of criterion a work item in Backlog states.
PARTS: Mapping[tuple[type[Criterion], ...], tuple[CriterionPart, ...]] = {
    (Scenario, Invariants, Cases): (CriterionPart.GIVEN, CriterionPart.WHEN, CriterionPart.THEN),
    (Defect, Reproduced, Failing): (
        CriterionPart.OBSERVED,
        CriterionPart.EXPECTED,
        CriterionPart.STEPS,
        CriterionPart.SEEN_ON,
    ),
    (Failing,): (CriterionPart.TEST,),
    (Hypothesis, Comparison): (
        CriterionPart.HYPOTHESIS,
        CriterionPart.OPTIONS,
        CriterionPart.MEASURES,
    ),
    (Hazard,): (CriterionPart.TRIGGER, CriterionPart.IMPACT, CriterionPart.RESPONSE),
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


def _then_amended(was: Scenario | Invariants | Cases, amendment: CriterionParts) -> Criterion:
    """The criterion of a Story or an Upkeep with its given, when and Then rewritten as named.

    The Then stays in the form it had unless the amendment gives one state, invariants or cases.
    """
    given = kept(amendment.given, was.given)
    when = kept(amendment.when, was.when)
    if amendment.then is not None:
        return make_scenario(given, when, amendment.then)
    if amendment.invariants is not None:
        return make_invariants(given, when, amendment.invariants)
    if amendment.cases is not None:
        return make_cases(given, when, amendment.cases)
    match was:
        case Scenario():
            return make_scenario(given, when, was.then)
        case Invariants():
            return make_invariants(given, when, was.invariants)
        case Cases():
            return make_cases(given, when, [(each.input, each.output) for each in was.cases])
        case _ as unreachable:
            assert_never(unreachable)


def _spike_amended(was: Hypothesis | Comparison, amendment: CriterionParts) -> Criterion:
    """The criterion of a Spike with its question rewritten, or stated as options and measures.

    The hypothesis is amended alone; options and measures given replace those it had, and a
    question given options needs measures too. Raises NoSuchPartError when the hypothesis is
    given beside them and ComparisonError when --measure is given to a question alone or the
    comparison is malformed.
    """
    options, measures = amendment.options, amendment.measures
    if amendment.hypothesis is not None:
        if options is not None or measures is not None:
            raise NoSuchPartError("--hypothesis is amended alone: not with --option or --measure")
        return make_hypothesis(amendment.hypothesis)
    match was:
        case Hypothesis():
            if options is None and measures is not None:
                raise ComparisonError("--measure goes with --option, not --hypothesis")
            return was if options is None else make_comparison(options, measures or [])
        case Comparison():
            return make_comparison(kept(options, was.options), kept(measures, was.measures))
        case _ as unreachable:
            assert_never(unreachable)


def amended_criterion(named: str, was: Criterion, amendment: CriterionParts) -> Criterion:
    """The criterion with the parts the amendment names rewritten.

    Invariants and Cases keep theirs when the given or the when is rewritten, and turn back into one
    state when the then is; a comparison turns into a question when the hypothesis is. Raises
    NoSuchPartError when it names a part of another form of criterion or the criterion is
    answered, EmptyPartError when a part is blank, and SeenOnError when a seen on given is neither a
    version nor a commit sha.
    """
    for form, parts in PARTS.items():
        foreign = not isinstance(was, form)
        if foreign and any(getattr(amendment, part) is not None for part in parts):
            raise NoSuchPartError(f"{named} has no {listed(parts)}: it states {STATES[type(was)]}")
    if not isinstance(was, Scenario | Invariants | Cases):
        stated = tuple(
            part
            for part in (CriterionPart.INVARIANTS, CriterionPart.CASES)
            if getattr(amendment, part) is not None
        )
        if stated:
            raise NoSuchPartError(f"{named} has no {listed(stated)}: it states {STATES[type(was)]}")
    if amendment.seen_on is not None:
        make_seen_on(amendment.seen_on)
    match was:
        case Scenario() | Invariants() | Cases():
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
        case Hypothesis() | Comparison():
            return _spike_amended(was, amendment)
        case Answer() | Chosen():
            raise NoSuchPartError(f"{named} is answered: its hypothesis is not amended")
        case AnsweredHazard():
            raise NoSuchPartError(f"{named} is answered: its trigger and impact are not amended")
        case Hazard():
            response = kept(amendment.response, was.response)
            return make_hazard(
                kept(amendment.trigger, was.trigger),
                kept(amendment.impact, was.impact),
                response if response.strip() else None,
            )
        case _ as unreachable:
            assert_never(unreachable)
