"""The meaning of a term amended in place: its relations and its day added stay, git keeps the old.

It runs on the store of a record, as the commands of a work item do. A term of the process keeps
its name and its side; its meaning is amended as that of any term is.
"""

from collections.abc import Sequence
from dataclasses import replace

from flowgraph.across.term_remove import ProcessTermError, standing
from flowgraph.across.term_rename import rename_term_item
from flowgraph.criterion import said
from flowgraph.item.commands import MESSAGE, Written
from flowgraph.item.id import id_spelled
from flowgraph.store.store import Store
from flowgraph.term import KINDS, TermError, is_term_name
from flowgraph.term.category import TAKEN_BACK, Category
from flowgraph.term.declared import naming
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
    if side is TermOf.PROCESS and term.category is not None:
        raise TermError(
            f"{name} has the category {term.category.value}: take it back with --category none"
        )
    store.terms.save_term(replace(term, side=side))
    return Written(
        f"put {name} on the side of the {side.value}\n",
        MESSAGE.format(f"put term {name} on the side of the {side.value}"),
    )


def put_term_category(name: str, category: Category | None, store: Store) -> Written:
    """Give the term of that name that category, or take its category back with None; saved.

    Raises TermNotFoundError when the record holds no such term, ProcessTermError for a term of
    the process, on either side, that is given one, and TermError for a term that has the category
    already or has none to take back, for the category relation taken from a term that names a
    declared relation that stands, and for it given to is-a or part-of; nothing is saved.
    """
    term = store.terms.load_term(name)
    if term.category is Category.RELATION and category is not Category.RELATION:
        held = {each: store.terms.load_term(each) for each in store.terms.find_term_names()}
        used = [each for each in naming(name, held) if each[1] == name]
        if used:
            raise TermError(f"{name} keeps the category relation: {standing(used[0])}")
    if category is Category.RELATION and name in KINDS:
        raise TermError(f"{name} cannot take the category relation: fgraph keeps {name} itself")
    if category is None:
        if term.category is None:
            raise TermError(f"{name} has no category")
        store.terms.save_term(replace(term, category=None))
        return Written(f"took back the category of {name}\n", MESSAGE.format(f"amend term {name}"))
    if term_of(name, term.side) is TermOf.PROCESS:
        raise ProcessTermError(f"{name} cannot take a category: it is a term of the process")
    if term.category is category:
        raise TermError(f"{name} is of the category {category.value} already")
    store.terms.save_term(replace(term, category=category))
    return Written(
        f"gave {name} the category {category.value}\n",
        MESSAGE.format(f"give term {name} the category {category.value}"),
    )


def amend_term_item(
    name: str,
    means: str | None,
    beside: Sequence[str],
    store: Store,
    new: str | None = None,
    side: TermOf | None = None,
    category: str | None = None,
) -> Written:
    """Change the meaning of the term of that name to means, rename it to new or put it on a side.

    The options given beside --means are named by beside. Raises NoSuchPartError for one of them,
    NoPartError when means is None, EmptyPartError when it is blank, TermNotFoundError when the
    record holds no such term and ProcessTermError for a term of the process renamed or put on a
    side; nothing is saved.
    A new name renames the term (`rename_term_item`), and --means or any option beside it is
    refused. A side puts the term on it (`put_term_side`), the other parts left as they were; a
    category, one of its four words or none, gives it that one (`put_term_category`).
    """
    if category is not None:
        return put_term_category(
            name, None if category == TAKEN_BACK else Category(category), store
        )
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
    store.terms.save_term(replace(term, meaning=meaning))
    return Written(f"amended {name}\n", MESSAGE.format(f"amend term {name}"))
