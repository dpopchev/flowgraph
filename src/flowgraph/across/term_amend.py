"""The meaning of a term amended in place: its relations and its day added stay, git keeps the old.

It runs on the store of a record, as the commands of a work item do. A term of the process keeps
its meaning, and the other parts of a term are not amended here.
"""

from collections.abc import Sequence
from dataclasses import replace

from flowgraph.across.term_remove import ProcessTermError
from flowgraph.across.term_rename import rename_term_item
from flowgraph.criterion import said
from flowgraph.item.commands import MESSAGE, Written
from flowgraph.item.id import id_spelled
from flowgraph.store.store import Store
from flowgraph.term import TermError, is_term_name
from flowgraph.term.process import PROCESS, TermOf, term_of
from flowgraph.work_item import NoPartError, NoSuchPartError
from flowgraph.work_item.amend_criterion import listed


def is_term_id(text: str) -> bool:
    """True when the text is written as the name of a term, which no command reads as an id."""
    return is_term_name(text) and id_spelled(text) == text


def put_term_side(name: str, side: TermOf, store: Store) -> Written:
    """Put the term of that name on that side and save it; what the write says.

    Raises TermNotFoundError when the record holds no such term, ProcessTermError for one of the
    22 names of the process, on either side, and TermError for a term on the side already;
    nothing is saved.
    """
    term = store.terms.load_term(name)
    if name in PROCESS:
        raise ProcessTermError(f"{name} cannot be put on a side: it is a term of the process")
    if term.side is side:
        raise TermError(f"{name} is of the {side.value} already")
    store.terms.save_term(replace(term, side=side))
    return Written(
        f"put {name} on the side of the {side.value}\n",
        MESSAGE.format(f"put term {name} on the side of the {side.value}"),
    )


def amend_term_item(
    name: str,
    means: str | None,
    beside: Sequence[str],
    store: Store,
    new: str | None = None,
    side: TermOf | None = None,
) -> Written:
    """Change the meaning of the term of that name to means, rename it to new or put it on a side.

    The options given beside --means are named by beside. Raises NoSuchPartError for one of them,
    NoPartError when means is None, EmptyPartError when it is blank, TermNotFoundError when the
    record holds no such term and ProcessTermError for a term of the process; nothing is saved.
    A new name renames the term (`rename_term_item`), and --means or any option beside it is
    refused. A side puts the term on it (`put_term_side`), the other parts left as they were.
    """
    if side is not None:
        return put_term_side(name, side, store)
    if new is not None:
        others = [each for each in beside if each != "--name"]
        return rename_term_item(
            name, new, [*others, *(["--means"] if means is not None else [])], store
        )
    if beside:
        raise NoSuchPartError(f"{name} has no {listed(tuple(beside))}: only --means amends a term")
    if means is None:
        raise NoPartError(f"amend rewrites no part of {name}: name one")
    meaning = said("meaning", means)
    term = store.terms.load_term(name)
    if term_of(name) is TermOf.PROCESS:
        raise ProcessTermError(f"{name} cannot be amended: it is a term of the process")
    store.terms.save_term(replace(term, meaning=meaning))
    return Written(f"amended {name}\n", MESSAGE.format(f"amend term {name}"))
