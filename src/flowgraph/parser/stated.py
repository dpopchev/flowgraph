"""What the arguments of a command state of a work item: the criterion of an add, the decision of
a complete or a land, and the deviation of an amend."""

import argparse
from pathlib import Path

from flowgraph.across.knowledge_governed import governs_asked
from flowgraph.across.relation_depends import depends_asked
from flowgraph.across.term_about import about_asked
from flowgraph.criterion import (
    ComparisonError,
    Decision,
    OpenCriterion,
    make_cases,
    make_comparison,
    make_decision,
    make_failing,
    make_hazard,
    make_hypothesis,
    make_invariants,
    make_reproduced,
    make_scenario,
)
from flowgraph.criterion.seen_on import make_seen_on
from flowgraph.development.commit import OpenGit
from flowgraph.knowledge import DEVIATION, KnowledgeLine, make_knowledge_line
from flowgraph.parent import parent_asked, realizes_asked
from flowgraph.record import Now
from flowgraph.spike.description import check_spike_description
from flowgraph.spike.model import is_spike_id
from flowgraph.store.store import Store
from flowgraph.work_item import Amendment, make_complexity
from flowgraph.work_item.amend import AmendedName, NameTakenBack
from flowgraph.work_item.external_name import make_external_name
from flowgraph.work_kind import WorkKind


def amend_description_checked(args: argparse.Namespace) -> None:
    """Raise SpikeDescriptionError when amend gives a Spike a description lacking its lines.

    Only a description the command line or the tool gives is checked, and only of a Spike: a
    tracker pull calls amend_any_item without it, so a pulled description is never refused here.
    """
    if args.description is not None and is_spike_id(args.id):
        check_spike_description(args.description)


def criterion_added(args: argparse.Namespace) -> OpenCriterion:
    """The criterion the arguments of an add state, in the form the kind added takes.

    A Story given --invariant states its Then in invariants, one given --case in cases; a Spike
    given --option compares its options on its measures; a Risk states its trigger, its impact and
    its response. Raises EmptyPartError naming the first part that is blank, FailingTestError when a
    Bug's --test is not PATH::NAME on one line, SeenOnError when a Bug's seen on is neither a
    version nor a commit sha, InvariantsError or CasesError when fewer invariants or cases are given
    than the Then takes, and ComparisonError when a Spike's options or measures are malformed or
    --measure is given with --hypothesis.
    """
    match args.kind:
        case WorkKind.BUG:
            seen_on = make_seen_on(args.seen_on)
            if args.test is not None:
                return make_failing(args.observed, args.expected, args.test, seen_on)
            return make_reproduced(args.observed, args.expected, args.steps, seen_on)
        case WorkKind.SPIKE if args.option is not None:
            return make_comparison(args.option, args.measure or [])
        case WorkKind.SPIKE:
            if args.measure is not None:
                raise ComparisonError("--measure goes with --option, not --hypothesis")
            return make_hypothesis(args.hypothesis)
        case WorkKind.RISK:
            return make_hazard(args.trigger, args.impact, args.response)
        case WorkKind.STORY | WorkKind.UPKEEP if args.invariant is not None:
            return make_invariants(args.given, args.when, args.invariant)
        case WorkKind.STORY | WorkKind.UPKEEP if args.case is not None:
            return make_cases(args.given, args.when, args.case)
        case _:
            return make_scenario(args.given, args.when, args.then)


def decision_given(
    args: argparse.Namespace, store: Store, directory: Path, open_git: OpenGit
) -> Decision | None:
    """The decision the arguments of a complete or a land give, none when they give none.

    Its terms are those of --about, each a term of the record, its files those of --governs, as
    fgraph note reads them. Raises DecisionError when an answer, a term or a file is given
    without its decision, and TermError for a term the record does not hold.
    """
    about = about_asked(args.about, store) or ()
    governs = governs_asked(args.governs, directory, open_git)
    return make_decision(args.decision, args.answer, about, governs)


def deviation_given(args: argparse.Namespace, now: Now) -> KnowledgeLine | None:
    """The deviation the arguments of an amend give, none when they give none.

    It is a line of kind deviation about no term, governing no file; the clock is read only when
    a text is given. Raises EmptyPartError when the text is blank.
    """
    if args.deviation is None:
        return None
    return make_knowledge_line(DEVIATION, args.deviation, now())


def amendment_given(args: argparse.Namespace, amended: str | None, store: Store) -> Amendment:
    """The parts of a work item, a Feature or a Task the arguments of an amend rewrite.

    The Then is one state, or the invariants or the cases given; amended is the work item whose
    dependencies are rewritten, none for a Feature. Raises the refusals of the ids and terms read.
    """
    return Amendment(
        title=args.title,
        description=args.description,
        guard=args.guard,
        given=args.given,
        when=args.when,
        then=args.then,
        invariants=None if args.invariant is None else tuple(args.invariant),
        cases=None if args.case is None else tuple(args.case),
        observed=args.observed,
        expected=args.expected,
        steps=args.steps,
        seen_on=args.seen_on,
        hypothesis=args.hypothesis,
        options=None if args.option is None else tuple(args.option),
        measures=None if args.measure is None else tuple(args.measure),
        test=args.test,
        trigger=args.trigger,
        impact=args.impact,
        response=args.response,
        parent=None if args.parent is None else parent_asked(args.parent),
        depends_on=depends_asked(args.depends_on, amended, store),
        about=about_asked(args.about, store),
        complexity=None if args.complexity is None else make_complexity(args.complexity),
        realizes=realizes_asked(args.realizes),
        output=args.output,
        check=args.check,
        external_name=_name_given(args.external_name),
    )


def _name_given(text: str | None) -> AmendedName | None:
    """The external name --external-name writes, none where it takes it back or is not given.

    Raises ExternalNameError when the text is blank.
    """
    match text:
        case None:
            return None
        case NameTakenBack.NONE:
            return NameTakenBack.NONE
        case _:
            return make_external_name(text)
