"""The relations a user declares between two terms, each named by a term of the category relation.

A declared relation is kept in the file of the term it starts from, under the table relations: the
name of the relation over the names of the terms it relates that one to, in order of their
relating. A term with none has no such table, so its file is as it was before. Unlike is-a and
part-of, a declared relation may close a cycle and may relate a term to itself, as a payment tried
again follows itself; it is never walked by a read of the terms above a term.
"""

from collections.abc import Mapping
from dataclasses import replace

from flowgraph.term.model import KINDS, Term, TermError

# A declared relation as a read writes it: the term it starts from, its name, the term it ends on.
type Triple = tuple[str, str, str]

# The relations a term starts, each its name and the term it ends on, as Term.relations holds them.
type Pairs = tuple[tuple[str, str], ...]


def grouped(pairs: Pairs) -> Pairs:
    """The pairs by relation, in the order each was first declared, as the file holds them."""
    names = dict.fromkeys(name for name, _ in pairs)
    return tuple(pair for name in names for pair in pairs if pair[0] == name)


def declare(term: Term, relation: str, other: str) -> Term:
    """The term related to the other by the declared relation, the rest as it was.

    Raises TermError when the relation is is-a or part-of, which relate keeps, and when the term
    is related so already. The term may be the other.
    """
    if relation in KINDS:
        raise TermError(f"{relation} is a kind fgraph keeps, not a declared relation")
    if (relation, other) in term.relations:
        raise TermError(f"{term.name} {relation} {other} is held already")
    return replace(term, relations=grouped((*term.relations, (relation, other))))


def undeclare(term: Term, relation: str, other: str) -> Term:
    """The term with its declared relation to the other taken back, the rest as it was.

    Raises TermError when the term is not related so.
    """
    if (relation, other) not in term.relations:
        raise TermError(f"{term.name} is not {relation} {other}")
    return replace(term, relations=tuple(p for p in term.relations if p != (relation, other)))


def followed(pairs: Pairs, old: str, new: str) -> Pairs:
    """The pairs with the term old read as new, as the name of a relation and as its end."""
    return tuple((new if name == old else name, new if to == old else to) for name, to in pairs)


def naming(name: str, terms: Mapping[str, Term]) -> list[Triple]:
    """Every declared relation that names the term: from it first, then to it or by it, by term.

    A relation of a term to itself is listed once.
    """
    own = terms.get(name)
    first = [(name, by, to) for by, to in own.relations] if own is not None else []
    rest = [
        (each, by, to)
        for each in sorted(terms)
        if each != name
        for by, to in terms[each].relations
        if name in (by, to)
    ]
    return [*first, *rest]
