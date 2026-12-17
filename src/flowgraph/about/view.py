"""The links of an item, listed: each relation that holds of it, under a heading of its own.

A view: it reads the record as plain data and changes nothing. A work item lists its Feature, the
work items it depends on and those that depend on it, the one it was filed during and those filed
during it, what it supersedes and what supersedes it, what it amends and what amends it, its terms
and its knowledge lines; a Feature lists its work items, its terms and its knowledge lines. Every
other side of a relation is derived from the record, as `fgraph show` derives it. A term lists its
meaning and relations as `fgraph show` does, then what is about it and about every term above it:
each term it is part of or a kind of, and those above them, to any depth.
"""

from collections.abc import Sequence
from pathlib import Path
from typing import assert_never

from flowgraph.about.carried import term_files_here
from flowgraph.about.file import file_links, is_file_here, is_governed, is_touched
from flowgraph.about.item_types import item_types
from flowgraph.about.links import (
    About,
    ItemLinks,
    Linked,
    Reached,
    ReachedLine,
    TermLinks,
)
from flowgraph.about.modelled import ModelFile, read_model, read_part_model
from flowgraph.about.term import terms_above
from flowgraph.across.knowledge_list import collected, newest_first
from flowgraph.across.knowledge_supersede import superseded_rows
from flowgraph.across.relation_depends import bucketed, record_standing
from flowgraph.across.term_item import items_about
from flowgraph.brief.model import TermLine
from flowgraph.development.commit import OpenGit
from flowgraph.feature import FeatureDetail, feature_bucket, feature_detail
from flowgraph.item.id import ItemIdError, parse_shown_id
from flowgraph.parent import FeatureId, feature_id_text, parse_feature_id
from flowgraph.relation import Standing, depended_on_by
from flowgraph.risk import RISK
from flowgraph.shortfall.disk import tree_root
from flowgraph.status import rows_under
from flowgraph.status.rows import held_rows_by_id
from flowgraph.store.store import HELD_KINDS, Store
from flowgraph.term import TermNotFoundError, is_term_name
from flowgraph.term.category import Category
from flowgraph.term.declared import naming
from flowgraph.term.workflow import activities
from flowgraph.work_item import WorkItemDetail, WorkItemId


def _listed(
    ids: Sequence[str], titles: dict[str, str], record: dict[str, Standing]
) -> list[Linked]:
    """The work items of those ids, each linked: its id, its bucket and its title."""
    return [Linked(each, record[each].bucket, titles[each]) for each in ids]


def _terms(names: Sequence[str], store: Store) -> list[TermLine]:
    """The terms of those names, each with its meaning."""
    return [TermLine(name, store.terms.load_term(name).meaning) for name in names]


def _feature_line(text: str, store: Store) -> Linked:
    """The Feature of that id linked: its id, its bucket over its work items and its title."""
    feature_id = parse_feature_id(text)
    held = store.features.load_feature(feature_id)
    states = [row.state for row in rows_under(feature_id, store).values()]
    return Linked(text, feature_bucket(held, states), held.title)


def _item_links(
    detail: WorkItemDetail, store: Store, directory: Path, open_git: OpenGit
) -> ItemLinks:
    """The relations of a work item, in the order the view lists them, each with its links,
    then the types its commits changed, read from the git of the directory."""
    detail = bucketed(detail, store)
    record = record_standing(store, held_rows_by_id)
    titles = {row.id: row.title for row in held_rows_by_id(store).values()}
    own = [detail.superseded_by] if detail.superseded_by else []
    amends = [detail.amends] if detail.amends else []
    during = [detail.filed_during] if detail.filed_during else []
    links = {
        "feature": [_feature_line(detail.parent, store)] if detail.parent else [],
        "depends on": _listed([row.id for row in detail.depends_on], titles, record),
        "depended on by": _listed(depended_on_by(detail.id, record), titles, record),
        "filed during": _listed(during, titles, record),
        "filed here": _listed(detail.filed_here, titles, record),
        "supersedes": _listed(detail.supersedes, titles, record),
        "superseded by": _listed(own, titles, record),
        "amends": _listed(amends, titles, record),
        "amended by": _listed(detail.amended_by, titles, record),
    }
    knowledge = superseded_rows(detail.id, detail.knowledge, store)
    types = item_types(detail, store, directory, open_git)
    return ItemLinks(detail.id, detail.title, links, _terms(detail.about, store), knowledge, types)


def _feature_links(detail: FeatureDetail, feature: FeatureId, store: Store) -> ItemLinks:
    """The links of a Feature: its work items, its terms and its knowledge lines."""
    record = record_standing(store, held_rows_by_id)
    held = rows_under(feature, store).values()
    risks = [
        row for row in store.find_work_item_rows(RISK) if row.parent == feature_id_text(feature)
    ]
    titles = {row.id: row.title for row in [*held, *risks]}
    links = {
        "work items": _listed([row.id for row in held], titles, record),
        "risks": _listed([row.id for row in risks], titles, record),
    }
    knowledge = superseded_rows(feature_id_text(feature), detail.knowledge, store)
    return ItemLinks(
        feature_id_text(feature), detail.title, links, _terms(detail.about, store), knowledge
    )


def _model(
    name: str, part_of: dict[str, Sequence[str]], root: Path
) -> tuple[list[ModelFile], list[str]]:
    """The model of a term: its own modules, then the types of its wholes named after it.

    A path already read is not listed twice, and the unread of both reads are merged.
    """
    own, unread = read_model(name, root)
    wholes, left = read_part_model(name, root, part_of)
    read = {each.path for each in own}
    return (
        [*own, *(each for each in wholes if each.path not in read)],
        [*unread, *(path for path in left if path not in unread)],
    )


def _term_links(
    name: str, store: Store, directory: Path, open_git: OpenGit, record: Path
) -> TermLinks:
    """A term: its head, then the items and knowledge lines about it and above it, its files.

    The head is read as `term_head` reads it; the files are those of the completed items about
    the term itself (S-0233). Raises TermNotFoundError for a term the record holds none of.
    """
    term = store.terms.load_term(name)
    held = {each: store.terms.load_term(each) for each in store.terms.find_term_names()}
    above = [each.name for each in terms_above(name, held)]
    lines = collected(store)
    seen_items: set[str] = set()
    seen_lines: set[int] = set()
    items: list[Reached] = []
    knowledge: list[ReachedLine] = []
    for each in [name, *above]:
        via = "" if each == name else each
        for id_ in items_about(each, store):
            if id_ not in seen_items:
                seen_items.add(id_)
                items.append(Reached(id_, via))
        for line in newest_first(lines, None, each):
            if id(line) not in seen_lines:
                seen_lines.add(id(line))
                knowledge.append(ReachedLine(line, via))
    model, unread = _model(
        name, {each: one.part_of for each, one in held.items()}, tree_root(record, open_git)
    )
    return TermLinks(
        term.name,
        term.meaning,
        term.added,
        term.is_a,
        term.part_of,
        sorted(each for each, one in held.items() if name in one.is_a),
        sorted(each for each, one in held.items() if name in one.part_of),
        items,
        knowledge,
        term_files_here(name, store, directory, open_git, record),
        model,
        unread,
        term.category,
        naming(name, held),
        activities(name, held) if term.category is Category.WORKFLOW else None,
    )


def _is_path(text: str, directory: Path, store: Store, open_git: OpenGit) -> bool:
    """True when the text is a file on the disk, one a commit changed or one a line governs.

    A file a commit of the history of HEAD changed is one deleted since or not; the git read goes
    before the governed one, which loads every item of the record.
    """
    return (
        is_file_here(text, directory)
        or is_touched(text, directory, open_git)
        or is_governed(text, directory, store, open_git)
    )


def _is_new_path(text: str, directory: Path) -> bool:
    """True when the text is spelled as a path with a slash, no pattern mark and no directory.

    Such a path may be one no commit or line knows yet, so it is answered as a file with no links.
    """
    return (
        "/" in text and not any(mark in text for mark in "*?[") and not (directory / text).is_dir()
    )


def about_links(item: str, store: Store, directory: Path, open_git: OpenGit, record: Path) -> About:
    """The links of what is named: a work item, a Feature, a term or a file.

    The text is read as an id, then as a term, then as the path of a file from the directory
    fgraph runs in, read from the git work tree of the directory: a file on the disk, one a commit
    of the history of HEAD changed, a deleted file too, or one a line of the record governs.
    Raises FeatureIdError for a Feature id below 1, ItemIdError for a text that is none of them
    or a path git cannot answer for and no line governs, and the refusal of `fgraph show` for an
    id the record holds no item of. Nothing is written.
    """
    if is_term_name(item):
        try:
            return _term_links(item, store, directory, open_git, record)
        except TermNotFoundError as error:
            if _is_path(item, directory, store, open_git):
                return file_links(item, directory, store, open_git)
            raise ItemIdError(
                f"{item!r} is no Story, Upkeep, Bug, Spike, Risk or Feature id, no term in the"
                " record and no file"
            ) from error
    try:
        placed = parse_shown_id(item, HELD_KINDS)
    except ItemIdError:
        if _is_path(item, directory, store, open_git) or _is_new_path(item, directory):
            return file_links(item, directory, store, open_git)
        raise
    match placed:
        case FeatureId() as feature:
            detail = feature_detail(store.features.load_feature(feature))
            return _feature_links(detail, feature, store)
        case WorkItemId() as work_item:
            return _item_links(store.find_work_item_detail(work_item), store, directory, open_git)
        case _ as unreachable:
            assert_never(unreachable)
