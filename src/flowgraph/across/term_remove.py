"""A term removed by its name: its file is deleted, and git keeps what it was.

A term is removed only when nothing names it: no item whatever its bucket, no knowledge line,
no other term and no relation a user declared, at either end or as its name, and never a term of
the process. A line is never removed, so a term a line is about stays. It runs on the store of a
record, as the commands of a work item do.
"""

from flowgraph.across.term_item import term_shown
from flowgraph.criterion import said
from flowgraph.item.commands import MESSAGE, Written
from flowgraph.store.store import Store
from flowgraph.term.declared import Triple
from flowgraph.term.process import TermOf, term_of


class TermNamedError(Exception):
    """A term removed while an item, a knowledge line or another term names it."""


class ProcessTermError(Exception):
    """A term of the process removed: the words the record of fgraph words stay."""


def standing(triple: Triple) -> str:
    """What a refusal says of a declared relation that stands, and how it is taken back."""
    whole = " ".join(triple)
    return f"{whole} stands, taken back with fgraph relate {whole} --remove"


def remove_term_item(name: str, reason: str, store: Store) -> Written:
    """Remove the term of that name for the reason; what the write says.

    Raises TermNotFoundError when the record holds no such term, EmptyPartError when the reason
    is blank, ProcessTermError for a term of the process and TermNamedError, naming the first
    cause only, for a term an item, a knowledge line, another term or a declared relation names;
    nothing is deleted.
    """
    reason = said("reason", reason)
    store.terms.load_term(name)
    if term_of(name) is TermOf.PROCESS:
        raise ProcessTermError(f"{name} cannot be removed: it is a term of the process")
    shown = term_shown(name, store)
    by = f"{name} cannot be removed: "
    if shown.items:
        raise TermNamedError(f"{by}{shown.items[0]} is about it")
    if shown.knowledge:
        raise TermNamedError(f"{by}a knowledge line of {shown.knowledge[0].item} is about it")
    if shown.kinds:
        raise TermNamedError(f"{by}{shown.kinds[0]} is-a it")
    if shown.parts:
        raise TermNamedError(f"{by}{shown.parts[0]} is part-of it")
    if shown.relations:
        raise TermNamedError(by + standing(shown.relations[0]))
    store.terms.delete_term(name)
    return Written(f"removed {name}\n", MESSAGE.format(f"remove term {name}: {reason}"))
