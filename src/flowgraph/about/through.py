"""What fgraph about --through lists in place of the links: what is reached through several edges.

Of a work item, every work item it waits for through depends on (S-0176); of the ref of a
knowledge line, what it touched (S-0177); of a file, the live lines that govern it and every term
they reach through is a and part of (S-0178); of a term, the live lines about it and about each
term it is a kind of or part of (S-0266). A shell of the view: it reads the record as plain
data and writes nothing.
"""

from datetime import UTC, tzinfo
from pathlib import Path

from flowgraph.about.document import chosen_about_format
from flowgraph.about.file import is_file_here, is_governed
from flowgraph.about.rules import Rules, RuleTerm, rules_json, rules_text
from flowgraph.about.term import term_json, term_rules, term_text
from flowgraph.about.touched import line_touched, touched_json, touched_text
from flowgraph.about.waits import Waiting, Waits, waits_json, waits_text
from flowgraph.across.knowledge_governed import governed_by, placed
from flowgraph.across.knowledge_list import collected, newest_first
from flowgraph.across.knowledge_settled import settled
from flowgraph.across.relation_depends import record_standing
from flowgraph.across.term_reach import terms_reached
from flowgraph.development.commit import OpenGit
from flowgraph.item.id import ItemIdError, id_spelled, parse_shown_id
from flowgraph.output_format import OutputFormat
from flowgraph.relation import waits_through
from flowgraph.status.rows import held_rows_by_id
from flowgraph.store.store import HELD_KINDS, Store
from flowgraph.term import is_term_name
from flowgraph.work_item import WorkItemId


class AboutThroughError(ValueError):
    """A text --through of fgraph about is not answered for."""


# The refusal of a text that is no id of a work item, with the text in place of {item}.
THROUGH_TAKES = (
    "--through is answered for a work item, the ref of a knowledge line or a file: "
    "{item} is none of them"
)


def through_item(
    item: str,
    store: Store,
    directory: Path,
    open_git: OpenGit,
    format_: str = OutputFormat.TEXT,
    zone: tzinfo = UTC,
) -> str:
    """What the work item waits for through depends on, as text or as JSON.

    The format is chosen first, so one that is none is refused before the record is read. A text
    that is no id, no ref and no term of the record is the path of a file when it is a file from
    the directory or a line governs it: its rules answer, git never asked. Raises
    AboutThroughError for any other text, a Feature id included, and the refusal of `fgraph show`
    for an id the record holds no work item of. The days of a line are in the zone.
    """
    chosen = chosen_about_format(format_)
    if "#" in item:
        return _line_touched(item, store, chosen, zone)
    try:
        placed = parse_shown_id(item, HELD_KINDS)
    except ItemIdError as error:
        if _is_term(item, store):
            return _term(item, store, chosen, zone)
        if _is_file(item, store, directory, open_git):
            return _rules(item, store, directory, open_git, chosen, zone)
        raise AboutThroughError(THROUGH_TAKES.format(item=item)) from error
    if not isinstance(placed, WorkItemId):
        raise AboutThroughError(THROUGH_TAKES.format(item=item))
    detail = store.find_work_item_detail(placed)
    titles = {row.id: row.title for row in held_rows_by_id(store).values()}
    waiting = tuple(
        Waiting(each.id, each.bucket, titles[each.id], each.via)
        for each in waits_through(detail.id, record_standing(store, held_rows_by_id))
    )
    kinds = {kind.prefix: kind.noun.lower() for kind in HELD_KINDS}
    waits = Waits(detail.id, kinds[detail.id.partition("-")[0]], detail.title, waiting)
    return waits_json(waits) if chosen == OutputFormat.JSON else waits_text(waits)


def _is_file(text: str, store: Store, directory: Path, open_git: OpenGit) -> bool:
    """True when the text is no term of the record and names a file, on the disk or by a line."""
    if _is_term(text, store):
        return False
    return is_file_here(text, directory) or is_governed(text, directory, store, open_git)


def _is_term(text: str, store: Store) -> bool:
    """True when the text is a term of the record."""
    return is_term_name(text) and text in store.terms.find_term_names()


def _term(name: str, store: Store, chosen: str, zone: tzinfo) -> str:
    """The live lines that are not open about the term and the terms above it, as text or JSON."""
    held = {each: store.terms.load_term(each) for each in store.terms.find_term_names()}
    rules = term_rules(name, settled(collected(store)), held, held_rows_by_id(store).values())
    return term_json(rules) if chosen == OutputFormat.JSON else term_text(rules, zone)


def _rules(
    text: str, store: Store, directory: Path, open_git: OpenGit, chosen: str, zone: tzinfo
) -> str:
    """The live lines that are not open and govern the file, and the terms they reach.

    The answer is text or JSON.
    """
    named = {text, placed(text, directory, open_git(directory))}
    governed = [
        entry
        for entry in newest_first(settled(collected(store)), None)
        if governed_by(entry, named)
    ]
    held = {name: store.terms.load_term(name) for name in store.terms.find_term_names()}
    reached = tuple(
        RuleTerm(each.name, held[each.name].meaning, each.relation, each.source)
        for each in terms_reached(governed, held)
        if each.name in held
    )
    rules = Rules(text, tuple(governed), reached)
    return rules_json(rules) if chosen == OutputFormat.JSON else rules_text(rules, zone)


def _line_touched(text: str, store: Store, chosen: str, zone: tzinfo) -> str:
    """What the knowledge line of the ref in the text touched; the ref is read in any spelling."""
    item, mark, place = text.rpartition("#")
    ref = f"{id_spelled(item)}{mark}{place}"
    touched = line_touched(ref, collected(store), held_rows_by_id(store).values())
    if touched is None:
        raise AboutThroughError(
            f"{text} is no knowledge line of the record: "
            "fgraph knowledge lists each line with its ref"
        )
    return touched_json(touched) if chosen == OutputFormat.JSON else touched_text(touched, zone)
