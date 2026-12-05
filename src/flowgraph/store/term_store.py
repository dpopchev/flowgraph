"""The terms of a store: the reads and writes of the terms of one record, each already bound."""

from collections.abc import Callable
from dataclasses import dataclass
from typing import Never

from flowgraph.term import Term, TermNotFoundError


class NoTermStoreError(Exception):
    """A term saved into a store that was built without the terms of its record."""


def _hold_no_term(name: str) -> Never:
    """The load of a store that holds no term."""
    raise TermNotFoundError(name)


def _take_no_term(term: Term) -> Never:
    """The save of a store that takes no term."""
    raise NoTermStoreError(f"this store keeps no term: {term.name!r} is not saved")


@dataclass(frozen=True)
class TermStore:
    """The reads and writes of the terms of one record; delete_term removes one whole."""

    load_term: Callable[[str], Term]
    save_term: Callable[[Term], None]
    find_term_names: Callable[[], list[str]]
    delete_term: Callable[[str], None] = _hold_no_term


# The terms of a store built without them: it holds none and takes none.
NO_TERMS = TermStore(_hold_no_term, _take_no_term, list)
