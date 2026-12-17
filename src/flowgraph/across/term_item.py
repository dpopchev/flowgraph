"""A term named by its name: its add, its list and its view.

Each runs on the store of a record, as the commands of a work item do (`flowgraph.item.commands`).
"""

from collections.abc import Sequence
from dataclasses import dataclass, replace
from datetime import UTC, datetime, tzinfo

from flowgraph.across.knowledge_list import KnowledgeEntry, collected, newest_first
from flowgraph.across.term_declared import relate_declared
from flowgraph.feature import feature_detail
from flowgraph.item.commands import MESSAGE, Written
from flowgraph.item.id import id_spelled
from flowgraph.knowledge import zoned_day
from flowgraph.parent import parse_feature_id
from flowgraph.record import Now
from flowgraph.relation import Standing, closes_cycle
from flowgraph.store.store import HELD_KINDS, Store
from flowgraph.term.category import Category
from flowgraph.term.declared import Triple, naming
from flowgraph.term.model import KINDS, Term, TermError, make_term, named_by, relate, unrelate
from flowgraph.term.process import TermOf, term_of
from flowgraph.work_item import parse_work_item_id


class TermExistsError(ValueError):
    """A term added under a name the record holds already."""


def add_term_item(name: str, meaning: str, store: Store, now: Now) -> Written:
    """Add the term of that name with that meaning; what the write says.

    Raises TermError when the name is no term name, reads as the id of an item or reads as an id
    a command reads, as f15, EmptyPartError when the meaning is blank and TermExistsError when the
    record holds the name already; nothing is saved then.
    """
    term = make_term(name, meaning, now())
    spelled = id_spelled(name)
    if spelled != name:
        raise TermError(f"{name!r} reads as the id {spelled}: a term name is no id")
    if name in store.terms.find_term_names():
        raise TermExistsError(f"the record holds the term {name!r} already")
    store.terms.save_term(term)
    return Written(f"added {name}\n", MESSAGE.format(f"add term {name}"))


def relate_term_item(
    first: str, kind: str, second: str, store: Store, remove: bool = False
) -> Written:
    """Relate the first term to the second by that kind, or take that relation back; what it says.

    Raises TermNotFoundError for a term the record holds none of, TermError for a kind outside
    the set, a term related to itself, a relation kept already, a relation to take back that is
    not held and a relation that would close a cycle of its kind; nothing is saved then. Any other
    word is a declared relation (`relate_declared`).
    """
    if kind not in KINDS:
        return relate_declared(first, kind, second, store, remove)
    term = store.terms.load_term(first)
    store.terms.load_term(second)
    if remove:
        store.terms.save_term(unrelate(term, kind, second))
        return Written(f"unrelated {first} {kind} {second}\n", MESSAGE.format(f"unrelate {first}"))
    related = relate(term, kind, second)
    names = store.terms.find_term_names()
    held = {name: store.terms.load_term(name) for name in names}
    standing = {name: Standing("", False, named_by(each, kind)) for name, each in held.items()}
    if closes_cycle(first, [second], standing):
        raise TermError(f"{first} {kind} {second} would close a cycle: {second} is {kind} {first}")
    store.terms.save_term(related)
    return Written(f"related {first} {kind} {second}\n", MESSAGE.format(f"relate {first}"))


@dataclass(frozen=True)
class TermShown:
    """The term of fgraph show as plain data: its relations, its items and its knowledge lines."""

    name: str
    meaning: str
    added: datetime
    is_a: tuple[str, ...]
    part_of: tuple[str, ...]
    kinds: tuple[str, ...]
    parts: tuple[str, ...]
    items: tuple[str, ...] = ()
    knowledge: tuple[KnowledgeEntry, ...] = ()
    category: Category | None = None
    relations: tuple[Triple, ...] = ()


def _head_of(name: str, store: Store) -> TermShown:
    """The term of that name with its relations, and no item and no knowledge line yet.

    Its relations a user declared are each one that names it, at either end or as its name.
    """
    term = store.terms.load_term(name)
    others = [store.terms.load_term(each) for each in sorted(store.terms.find_term_names())]
    return TermShown(
        term.name,
        term.meaning,
        term.added,
        tuple(term.is_a),
        tuple(term.part_of),
        tuple(each.name for each in others if name in each.is_a),
        tuple(each.name for each in others if name in each.part_of),
        category=term.category,
        relations=tuple(naming(name, {each.name: each for each in others})),
    )


def term_shown(name: str, store: Store) -> TermShown:
    """The term of that name with the items and the knowledge lines about it.

    Raises TermNotFoundError when the record holds no such term.
    """
    return replace(
        _head_of(name, store),
        items=tuple(items_about(name, store)),
        knowledge=tuple(newest_first(collected(store), None, name)),
    )


def _head_text(shown: TermShown, zone: tzinfo = UTC) -> str:
    """The head of the text of a term: its meaning, its relations, its day added."""
    relations = [
        ("is a", ", ".join(shown.is_a)),
        ("part of", ", ".join(shown.part_of)),
        ("kinds", ", ".join(shown.kinds)),
        ("parts", ", ".join(shown.parts)),
    ]
    lines = "".join(f"  {label}  {named}\n" for label, named in relations if named)
    lines += "".join(f"  relation  {' '.join(each)}\n" for each in shown.relations)
    added = zoned_day(shown.added, zone)
    kept = "" if shown.category is None else f"  category  {shown.category.value}\n"
    return f"{shown.name}\n  means  {shown.meaning}\n{kept}{lines}  added  {added}\n"


def term_text(shown: TermShown, zone: tzinfo = UTC) -> str:
    """The text of the term: its head, then the items and the knowledge lines about it.

    The lines are the newest first, each with the id of its item; the days are in the zone.
    Nothing is listed for none.
    """
    items = ", ".join(shown.items)
    heading = "  knowledge\n" if shown.knowledge else ""
    return _head_text(shown, zone) + "".join(
        [
            f"  items  {items}\n" if items else "",
            heading,
            *(
                f"    {line.item}  {line.kind}  {zoned_day(line.noted, zone)}  {line.text}\n"
                for line in shown.knowledge
            ),
        ]
    )


def terms_held(
    store: Store, names: Sequence[str] = (), category: Category | None = None
) -> list[Term]:
    """The terms of the names given, by name once each; every term of the record for none.

    With a category, only the terms that have it. Raises TermNotFoundError for a name the record
    holds no term of.
    """
    held = sorted(set(names) or store.terms.find_term_names())
    terms = [store.terms.load_term(name) for name in held]
    return [term for term in terms if category is None or term.category is category]


def _line(term: Term) -> str:
    """One line of fgraph terms: the name, the meaning, then the category in brackets when set.

    Under it a line for each relation a user declared that the term starts.
    """
    kept = "" if term.category is None else f"  ({term.category.value})"
    held = "".join(f"    {term.name} {by} {to}\n" for by, to in term.relations)
    return f"  {term.name}  {term.meaning}{kept}\n{held}"


def terms_text(store: Store, names: Sequence[str] = (), category: Category | None = None) -> str:
    """The lines fgraph terms writes: the terms of the project, then those of the process.

    Each group is under 'project (N)' or 'process (N)', each term two columns in by name with its
    meaning; a group with no term is left out, and one line says so for none. The side of a term
    is term_of its name and the side its file says. The names alone, when given; a category in
    brackets after the meaning of a term that has one, and the terms of that category alone when
    it is given.
    """
    terms = terms_held(store, names, category)
    if not terms:
        what = "" if category is None else f" of the category {category.value}"
        return f"no terms{what} in the record\n"
    groups = (
        (side, [term for term in terms if term_of(term.name, term.side) is side])
        for side in (TermOf.PROJECT, TermOf.PROCESS)
    )
    return "".join(
        f"{side.value} ({len(held)})\n" + "".join(_line(t) for t in held)
        for side, held in groups
        if held
    )


def items_about(name: str, store: Store) -> list[str]:
    """The ids of the work items and Features of the record about the term of that name.

    The work items come first, by kind and number, then the Features.
    """
    details = [
        store.find_work_item_detail(parse_work_item_id(kind, row.id))
        for kind in HELD_KINDS
        for row in store.find_work_item_rows(kind)
    ]
    features = [
        feature_detail(store.features.load_feature(parse_feature_id(text)))
        for text in sorted(store.features.find_feature_ids())
    ]
    return [detail.id for detail in [*details, *features] if name in detail.about]


def term_head(name: str, store: Store, zone: tzinfo = UTC) -> str:
    """The head of the text of the term of that name: its meaning, its relations, its day added.

    Raises TermNotFoundError when the record holds no such term.
    """
    return _head_text(_head_of(name, store), zone)


def show_term(name: str, store: Store, zone: tzinfo = UTC) -> str:
    """The text of the term of that name: its meaning and the day it was added.

    The items and the knowledge lines about it follow its relations, read from the record.
    Raises TermNotFoundError when the record holds no such term.
    """
    return term_text(term_shown(name, store), zone)
