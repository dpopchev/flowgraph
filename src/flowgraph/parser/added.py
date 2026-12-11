"""The add of a work item the arguments of the command line name, made on the record."""

import argparse

from flowgraph.across.feature_item import parent_named
from flowgraph.across.relation_depends import amends_asked, depends_asked, filed_during_asked
from flowgraph.across.term_about import about_asked
from flowgraph.item.commands import Written, add_item, kind_named
from flowgraph.parent import NO_CRITERION, realizes_asked
from flowgraph.parser.stated import criterion_added
from flowgraph.record import Now
from flowgraph.store.store import Store
from flowgraph.work_item import Complexity, make_complexity
from flowgraph.work_item.external_name import ExternalName, make_external_name


def _complexity_asked(word: str | None) -> Complexity | None:
    """The complexity the option names; None when it is not given.

    Raises ComplexityError naming the three words when it is none of them.
    """
    return None if word is None else make_complexity(word)


def external_name_asked(text: str | None) -> ExternalName | None:
    """The external name the option writes; None when it is not given.

    Raises ExternalNameError when the text is blank.
    """
    return None if text is None else make_external_name(text)


def item_added(args: argparse.Namespace, store: Store, now: Now) -> Written:
    """Add the work item of the kind the arguments name, with its relations; what it says.

    Raises the refusal of the add; nothing is saved.
    """
    kind = kind_named(args.kind)
    under = parent_named(args.parent, store)
    criterion = criterion_added(args)
    depends_on = depends_asked(args.depends_on, None, store) or ()
    filed_during = filed_during_asked(args.filed_during, store)
    amends = amends_asked(args.amends, store)
    about = about_asked(args.about, store) or ()
    return add_item(
        kind,
        args.title,
        criterion,
        args.description,
        store,
        now,
        under,
        depends_on,
        filed_during,
        amends,
        about,
        _complexity_asked(args.complexity),
        realizes_asked(args.realizes) or NO_CRITERION,
        external_name_asked(args.external_name),
    )
