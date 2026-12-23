"""What fgraph about says of one id: its answer, and a warning for each module left out (S-0294)."""

from collections.abc import Iterable
from datetime import UTC, tzinfo
from pathlib import Path
from typing import assert_never

from flowgraph.about.document import about_json, chosen_about_format
from flowgraph.about.domains_said import domains_said
from flowgraph.about.links import FileLinks, ItemLinks, TermLinks
from flowgraph.about.text import file_text, item_text, term_about_text
from flowgraph.about.view import about_links
from flowgraph.across.term_item import term_head
from flowgraph.development.commit import OpenGit, Said
from flowgraph.output_format import OutputFormat
from flowgraph.store.store import Store


def about_said(
    item: str,
    store: Store,
    directory: Path,
    open_git: OpenGit,
    record: Path,
    format_: str = OutputFormat.TEXT,
    zone: tzinfo = UTC,
    domains: bool = False,
    regions: tuple[str, ...] = ("src",),
    exclude: tuple[str, ...] = (),
) -> Said:
    """The answer of fgraph about of one id, and a warning for each module not valid Python.

    The links are read once, so the git reads of a file stay one. The warning goes on the error
    stream whatever the format, so the JSON stays the JSON alone. Raises what `about_links`
    raises, the format first, before anything is warned. With domains the answer is the listing of
    the domains that hold a home of the term, read from the tracked files (S-0387).
    """
    if domains:
        return domains_said(item, store, open_git, record, format_, regions, exclude)
    chosen = chosen_about_format(format_)
    links = about_links(item, store, directory, open_git, record)
    match links:
        case ItemLinks():
            out = about_json(links) if chosen != OutputFormat.TEXT else item_text(links, zone)
            return Said(out, _warned(links.types.unread if links.types else (), "types", item))
        case FileLinks():
            return Said(
                about_json(links) if chosen != OutputFormat.TEXT else file_text(links, zone)
            )
        case TermLinks():
            out = (
                about_json(links)
                if chosen != OutputFormat.TEXT
                else term_head(links.name, store, zone) + term_about_text(links, zone)
            )
            return Said(out, _warned(links.unread, "model", item))
        case _ as unreachable:
            assert_never(unreachable)


def _warned(unread: Iterable[str], what: str, item: str) -> str:
    """One warning line for each module of the item that is not valid Python, left out of its
    model (a term) or of its types (a work item)."""
    return "".join(
        f"fgraph: warning: {path} is not valid Python: left out of the {what} of {item}\n"
        for path in unread
    )
