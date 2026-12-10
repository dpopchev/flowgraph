"""What the arguments of a command state of a work item: the criterion of an add, the decision of
a complete or a land, and the deviation of an amend."""

import argparse
from pathlib import Path

from flowgraph.across.knowledge_governed import governs_asked
from flowgraph.across.term_about import about_asked
from flowgraph.criterion import (
    Decision,
    OpenCriterion,
    make_cases,
    make_decision,
    make_hypothesis,
    make_reproduced,
    make_rules,
    make_scenario,
)
from flowgraph.development.commit import OpenGit
from flowgraph.knowledge import DEVIATION, KnowledgeLine, make_knowledge_line
from flowgraph.record import Now
from flowgraph.store.store import Store


def criterion_added(args: argparse.Namespace) -> OpenCriterion:
    """The criterion the arguments of an add state, in the form the kind added takes.

    A Story given --rule states its Then in rules, one given --case in cases. Raises
    EmptyPartError naming the first part that is blank, and RulesError or CasesError when fewer
    rules or cases are given than the Then takes.
    """
    match args.kind:
        case "bug":
            return make_reproduced(args.observed, args.expected, args.steps, args.seen_on)
        case "spike":
            return make_hypothesis(args.hypothesis)
        case "story" | "upkeep" if args.rule is not None:
            return make_rules(args.given, args.when, args.rule)
        case "story" | "upkeep" if args.case is not None:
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
