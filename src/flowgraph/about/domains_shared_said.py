"""What fgraph about --domains says with no term: the shapes two domains hold under different names
(S-0398)."""

from pathlib import Path

from flowgraph.about.document import chosen_about_format
from flowgraph.about.domains_said import read_listed
from flowgraph.about.domains_shared import shared_of
from flowgraph.about.domains_shared_text import shared_json, shared_text
from flowgraph.about.regions import no_region_line
from flowgraph.development.commit import OpenGit, Said
from flowgraph.item.id import ItemIdError
from flowgraph.output_format import OutputFormat
from flowgraph.shortfall.exclude import kept
from flowgraph.store.store import Store

# What fgraph about says with no id and no --domains, the line argparse said before the id was
# optional.
NO_ID = "the following arguments are required: ID"


def shared_said(
    store: Store,
    open_git: OpenGit,
    record: Path,
    format_: str = OutputFormat.TEXT,
    regions: tuple[str, ...] = ("src",),
    exclude: tuple[str, ...] = (),
) -> Said:
    """The shapes the domains of the regions hold under different names, as text or as JSON.

    The files are those git tracks under the regions, read from the work tree of the record, those
    under a path of about.exclude left out.
    Raises AboutFormatError for a format that is none and ItemIdError for a record in no git work
    tree. A repository with no shared shape is one line, status 0, and so is one whose regions hold
    no file. Writes nothing.
    """
    chosen = chosen_about_format(format_)
    work_tree = open_git(record)
    if work_tree is None:
        raise ItemIdError("--domains reads the files git tracks: the record is in no git work tree")
    texts = read_listed(work_tree.path, kept(work_tree.source_files(regions), exclude))
    if not texts and chosen == OutputFormat.TEXT:
        return Said(no_region_line(regions))
    shapes = shared_of(store.terms.find_term_names(), texts)
    if chosen == OutputFormat.TEXT:
        return Said(shared_text(shapes, regions))
    return Said(shared_json(shapes))
