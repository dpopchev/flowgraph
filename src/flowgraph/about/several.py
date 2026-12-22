"""What fgraph about ID... --through lists for several paths and terms at once (S-0226).

The live lines that are not open and govern any of the paths or are about any of the terms,
each once, newest first, and the terms those lines reach. A line that governs a folder governs
the path under it; a term gives the lines about it and about the terms above it. A path not in
the work tree is named, since a plan names the files it will make. A shell of the view: it reads
the record as plain data and writes nothing.
"""

import json
from dataclasses import dataclass
from datetime import UTC, tzinfo
from pathlib import Path
from textwrap import indent

from flowgraph.about.document import chosen_about_format, entry_part
from flowgraph.about.file import is_governed, is_touched
from flowgraph.about.rules import Rules, RuleTerm
from flowgraph.about.term import terms_above
from flowgraph.about.through import AboutThroughError
from flowgraph.across.knowledge_governed import governed_by, placed
from flowgraph.across.knowledge_list import collected, knowledge_text, newest_first
from flowgraph.across.knowledge_settled import settled
from flowgraph.across.term_reach import terms_reached
from flowgraph.development.commit import OpenGit
from flowgraph.item.id import ItemIdError, parse_shown_id
from flowgraph.output_format import OutputFormat
from flowgraph.store.store import HELD_KINDS, Store
from flowgraph.term import is_term_name

# The refusal of several ids without --through.
SEVERAL_THROUGH = "several ids are answered with --through: fgraph about ID... --through"


@dataclass(frozen=True)
class Asked:
    """The ids of a read, sorted: the terms, the paths as asked and the places they name."""

    terms: tuple[str, ...]
    paths: tuple[str, ...]
    places: frozenset[str]
    missing: tuple[str, ...]


def asked(ids: list[str], store: Store, directory: Path, open_git: OpenGit) -> Asked:
    """Each id read as a term or as a path; raises AboutThroughError for one that is neither.

    A term is a name the record holds. A path is a file or a folder of the work tree, a path a line
    governs, or any text with a slash, which then is not in the repository. A ref, the id of an
    item, a bare word that is no term and a path outside the work tree are refused.
    """
    held = set(store.terms.find_term_names())
    work_tree = open_git(directory)
    terms: list[str] = []
    paths: list[str] = []
    places: set[str] = set()
    missing: list[str] = []
    for each in dict.fromkeys(ids):
        if is_term_name(each) and each in held:
            terms.append(each)
            continue
        if not _is_path(each, directory, store, open_git):
            raise AboutThroughError(f"{each} is no term of the record, and no path")
        place = placed(each, directory, work_tree)
        if work_tree is not None and place is None:
            raise AboutThroughError(
                f"{each} is outside the git work tree {work_tree.path.resolve()}"
            )
        paths.append(each)
        places.update({each, place or each})
        if not (directory / each).exists():
            missing.append(each)
    return Asked(tuple(terms), tuple(paths), frozenset(places), tuple(missing))


def _is_path(text: str, directory: Path, store: Store, open_git: OpenGit) -> bool:
    """True when the text is a path: on the disk, in a commit, under a line, or with a slash."""
    if "#" in text:
        return False
    if (
        (directory / text).exists()
        or is_touched(text, directory, open_git)
        or is_governed(text, directory, store, open_git)
    ):
        return True
    try:
        parse_shown_id(text, HELD_KINDS)
    except ItemIdError:
        return "/" in text
    return False


def several_rules(
    ids: list[str], store: Store, directory: Path, open_git: OpenGit
) -> tuple[Asked, Rules]:
    """The ids as asked and the rules of them: the live lines not open, and their terms."""
    read = asked(ids, store, directory, open_git)
    held = {name: store.terms.load_term(name) for name in store.terms.find_term_names()}
    about = {
        name
        for term in read.terms
        for name in (term, *(above.name for above in terms_above(term, held)))
    }
    lines = [
        entry
        for entry in newest_first(settled(collected(store)), None)
        if governed_by(entry, read.places) or about & set(entry.about)
    ]
    reached = tuple(
        RuleTerm(each.name, held[each.name].meaning, each.relation, each.source)
        for each in terms_reached(lines, held)
        if each.name in held
    )
    return read, Rules(", ".join(ids), tuple(lines), reached)


def several_about(
    ids: list[str],
    store: Store,
    directory: Path,
    open_git: OpenGit,
    format_: str,
    zone: tzinfo = UTC,
) -> str:
    """The lines and terms of several ids, as text or as JSON; the format is chosen first.

    Raises AboutThroughError for an id that is no term and no path, and AboutFormatError for a
    format that is none.
    """
    chosen = chosen_about_format(format_)
    read, rules = several_rules(ids, store, directory, open_git)
    return (
        several_json(ids, read, rules)
        if chosen == OutputFormat.JSON
        else several_text(read, rules, zone)
    )


def several_text(read: Asked, rules: Rules, zone: tzinfo = UTC) -> str:
    """The rules as text, then the paths not in the repository under their heading.

    Each line is worded as fgraph knowledge words it, so it can be cited by its ref; its day is
    in the zone.
    """
    if not rules.governed_by:
        body = f"no live standing line of the record governs or is about {rules.path}\n"
    else:
        body = _section(
            "Governed by", knowledge_text(list(rules.governed_by), None, None, zone=zone)
        )
    terms = "".join(
        f"{each.name}  {each.meaning}  ({each.source} {each.relation} {each.name})\n"
        for each in rules.terms
    )
    missing = "".join(f"{each}\n" for each in read.missing)
    return body + _section("Terms", terms) + _section("Not in the repository", missing)


def _section(heading: str, lines: str) -> str:
    """The lines two columns in under their heading; empty for none."""
    return f"{heading}\n{indent(lines, '  ')}" if lines else ""


def several_json(ids: list[str], read: Asked, rules: Rules) -> str:
    """The rules as JSON, its keys sorted, ending in a newline."""
    document = {
        "governed_by": [entry_part(each) for each in rules.governed_by],
        "ids": list(dict.fromkeys(ids)),
        "kind": "several",
        "missing": list(read.missing),
        "terms": [
            {
                "from": each.source,
                "meaning": each.meaning,
                "name": each.name,
                "relation": each.relation,
            }
            for each in rules.terms
        ],
    }
    return json.dumps(document, indent=2, sort_keys=True) + "\n"
