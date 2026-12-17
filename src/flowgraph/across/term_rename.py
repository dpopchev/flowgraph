"""A term renamed: it and every item, line and relation that names it follow to the new name.

The term is saved under the new name with its meaning, day and relations, those a user declared
too, whether it starts one, ends one or names one; the other terms and every work item and
Feature in any state are rewritten to name it, and the old one is deleted, all before the one
commit its write is. Git keeps the old name. It runs on the store of a record,
as the commands of a work item do. Nothing is saved when any part is refused.
"""

from collections.abc import Sequence
from dataclasses import replace

from flowgraph.across.term_item import TermExistsError
from flowgraph.across.term_remove import ProcessTermError
from flowgraph.feature import BlockedFeature, FeatureState, StartedFeature
from flowgraph.item.commands import MESSAGE, Written
from flowgraph.item.id import id_spelled
from flowgraph.knowledge import KnowledgeLine
from flowgraph.parent import feature_id_text, parse_feature_id
from flowgraph.store.store import HELD_KINDS, Store
from flowgraph.term import KINDS, Term, TermError, make_term
from flowgraph.term.category import Category
from flowgraph.term.declared import followed
from flowgraph.term.process import TermOf, term_of
from flowgraph.work_item import (
    NoSuchPartError,
    WorkItemState,
    parse_work_item_id,
    work_item_id_text,
)
from flowgraph.work_item.amend_criterion import listed
from flowgraph.work_item.model import BlockedWorkItem, StartedWorkItem


class TermAboutStartedError(Exception):
    """A term renamed while a started or blocked item is about it, or has a line about it."""


def _followed(names: Sequence[str], old: str, new: str) -> tuple[str, ...]:
    """The names with old read as new, in order."""
    return tuple(new if name == old else name for name in names)


def _lines_followed(
    lines: Sequence[KnowledgeLine], old: str, new: str
) -> tuple[KnowledgeLine, ...]:
    """The knowledge lines with the term old they are about read as new."""
    return tuple(replace(line, about=_followed(line.about, old, new)) for line in lines)


def _names(item: WorkItemState | FeatureState, old: str) -> bool:
    """True when the item is about the term, or a line of it is."""
    return old in item.about or any(old in line.about for line in item.knowledge)


def _held(store: Store) -> list[WorkItemState | FeatureState]:
    """Every work item and Feature of the record, in any state."""
    items = [
        store.load_work_item(parse_work_item_id(kind, row.id))
        for kind in HELD_KINDS
        for row in store.find_work_item_rows(kind)
    ]
    features = [
        store.features.load_feature(parse_feature_id(text))
        for text in sorted(store.features.find_feature_ids())
    ]
    return [*items, *features]


def _refuse_started(old: str, held: list[WorkItemState | FeatureState]) -> None:
    """Raise TermAboutStartedError for the first started or blocked item that names the term."""
    for item in held:
        if not _names(item, old):
            continue
        match item:
            case StartedFeature() | BlockedFeature():
                text = feature_id_text(item.id)
            case StartedWorkItem() | BlockedWorkItem():
                text = work_item_id_text(item.id)
            case _:
                continue
        raise TermAboutStartedError(f"{old} cannot be renamed: {text} is started and names it")


def rename_term_item(old: str, new: str, beside: Sequence[str], store: Store) -> Written:
    """Rename the term old to new, everything that names it following; what the write says.

    The options given beside --name are named by beside. Raises NoSuchPartError for one of them,
    TermNotFoundError when the record holds no term old, ProcessTermError for a term of the
    process, old or new, TermExistsError when it holds new, TermError when new is no term name
    or reads as an id, or when old is of the category relation and new is is-a or part-of, and
    TermAboutStartedError for a started or blocked work item or Feature about old or with a line
    about it; nothing is saved.
    """
    if beside:
        raise NoSuchPartError(f"{old} has no {listed(tuple(beside))}: --name renames a term alone")
    term = store.terms.load_term(old)
    for name in (old, new):
        if term_of(name) is TermOf.PROCESS:
            raise ProcessTermError(f"{name} cannot be renamed: it is a term of the process")
    if term.category is Category.RELATION and new in KINDS:
        raise TermError(f"{new} cannot take the category relation: fgraph keeps {new} itself")
    names = store.terms.find_term_names()
    if new in names:
        raise TermExistsError(f"the record holds the term {new!r} already")
    renamed = replace(
        make_term(new, term.meaning, term.added),
        is_a=term.is_a,
        part_of=term.part_of,
        side=term.side,
        category=term.category,
        relations=followed(term.relations, old, new),
    )
    if id_spelled(new) != new:
        raise TermError(f"{new!r} reads as the id {id_spelled(new)}: a term name is no id")
    held = _held(store)
    _refuse_started(old, held)
    store.terms.save_term(renamed)
    for name in names:
        other: Term = store.terms.load_term(name)
        declared = any(old in pair for pair in other.relations)
        if name != old and (old in other.is_a or old in other.part_of or declared):
            store.terms.save_term(
                replace(
                    other,
                    is_a=_followed(other.is_a, old, new),
                    part_of=_followed(other.part_of, old, new),
                    relations=followed(other.relations, old, new),
                )
            )
    for item in held:
        if _names(item, old):
            item = replace(
                item,
                about=_followed(item.about, old, new),
                knowledge=_lines_followed(item.knowledge, old, new),
            )
            if isinstance(item, FeatureState):
                store.features.save_feature(item)
            else:
                store.save_work_item(item)
    store.terms.delete_term(old)
    return Written(f"renamed {old} to {new}\n", MESSAGE.format(f"rename term {old} to {new}"))
