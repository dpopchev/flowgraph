"""What fgraph about TERM --domains says: the homes of the term in the tracked files (S-0387)."""

import ast
from functools import partial
from pathlib import Path

from flowgraph.about.document import chosen_about_format
from flowgraph.about.domains_callers import reading_of, with_commands
from flowgraph.about.domains_moves import actions_of
from flowgraph.about.domains_relations import relations_of
from flowgraph.about.domains_role import listing_of
from flowgraph.about.domains_shape import shapes_of
from flowgraph.about.domains_tex_links import text_relations_of
from flowgraph.about.domains_text import domains_json, domains_text
from flowgraph.about.domains_world import states_of, world_of
from flowgraph.about.regions import no_region_line
from flowgraph.about.source import Parse, Source
from flowgraph.development.commit import OpenGit, Said
from flowgraph.item.id import ItemIdError
from flowgraph.output_format import OutputFormat
from flowgraph.shortfall.exclude import kept
from flowgraph.store.store import Store
from flowgraph.term import is_term_name


def read_listed(root: Path, paths: list[str], parse: Parse = ast.parse) -> dict[str, str]:
    """Adapter: the text of each .py and .tex file listed, by path; "" for a link or a file that
    cannot be read.

    The paths are those git tracks, so build output the disk holds is never read. Each text is a
    Source that parses itself through parse the first time a reader asks, so a file is parsed once
    in a run.
    """
    texts: dict[str, str] = {}
    for path in paths:
        target = root / path
        try:
            texts[path] = Source(
                target.read_text(encoding="utf-8")
                if path.endswith((".py", ".tex")) and not target.is_symlink()
                else "",
                parse,
            )
        except OSError, ValueError:
            texts[path] = Source("", parse)
    return texts


def domains_said(
    item: str,
    store: Store,
    open_git: OpenGit,
    record: Path,
    format_: str = OutputFormat.TEXT,
    regions: tuple[str, ...] = ("src",),
    exclude: tuple[str, ...] = (),
    parse: Parse = ast.parse,
) -> Said:
    """The domains of the regions that hold a home of the term, as text or as JSON.

    The files are those git tracks under the regions, src/ unless about.regions lists others, read
    from the work tree of the record, those under a path of about.exclude left out. Raises
    AboutFormatError for a format that is none, ItemIdError for a text that is no term name,
    TermNotFoundError for a term the record holds none of, and ItemIdError too for a record in no
    git work tree. A term with no home is one line, status 0, and so is a repository whose regions
    hold no file; a name read as a role of a package is left out, and a file that is not valid
    Python is warned of, one line each. Each file is parsed at most once, through parse. Writes
    nothing.
    """
    chosen = chosen_about_format(format_)
    if not is_term_name(item):
        raise ItemIdError(f"--domains is answered for a term: {item!r} is not a term name")
    term = store.terms.load_term(item)
    work_tree = open_git(record)
    if work_tree is None:
        raise ItemIdError("--domains reads the files git tracks: the record is in no git work tree")
    files = kept(work_tree.source_files(regions), exclude)
    texts = read_listed(work_tree.path, files, parse)
    if not texts and chosen == OutputFormat.TEXT:
        return Said(no_region_line(regions))
    listing = listing_of(item, texts)
    warning = "".join(
        f"fgraph: warning: {path} is not valid Python: left out of the domains of {item}\n"
        for path in listing.unread
    )
    read = texts if listing.domains else {}  # a term with no home reads no other file
    shapes = shapes_of(item, listing.domains, read)
    vocabulary = store.terms.find_term_names()
    world = world_of(vocabulary, read)
    actions = with_commands(
        {each.path: actions_of(each, read) for each in listing.domains},
        reading_of(read),
        read,
        states_of(world),
    )
    relations = relations_of(item, vocabulary, read, world)
    shown = partial(domains_text, regions=regions) if chosen == OutputFormat.TEXT else domains_json
    links = text_relations_of(listing.domains, vocabulary, read)
    said = shown(
        term.name, term.meaning, listing.domains, listing.role, shapes, actions, relations, links
    )
    return Said(said, warning)
