"""What fgraph about says of one id: its answer, and a warning for each module left out (S-0294)."""

from datetime import UTC, tzinfo
from pathlib import Path
from typing import assert_never

from flowgraph.about.document import TEXT, about_json, chosen_about_format
from flowgraph.about.links import FileLinks, ItemLinks, TermLinks
from flowgraph.about.text import file_text, item_text, term_about_text
from flowgraph.about.view import about_links
from flowgraph.across.term_item import term_head
from flowgraph.development.commit import OpenGit, Said
from flowgraph.store.store import Store


def about_said(
    item: str,
    store: Store,
    directory: Path,
    open_git: OpenGit,
    record: Path,
    format_: str = TEXT,
    zone: tzinfo = UTC,
) -> Said:
    """The answer of `about_item`, and a warning line for each module of a term not valid Python.

    The links are read once, so the git reads of a file stay one. The warning goes on the error
    stream whatever the format, so the JSON stays the JSON alone. Raises what `about_item`
    raises, the format first, before anything is warned.
    """
    chosen = chosen_about_format(format_)
    links = about_links(item, store, directory, open_git, record)
    match links:
        case ItemLinks():
            return Said(about_json(links) if chosen != TEXT else item_text(links, zone))
        case FileLinks():
            return Said(about_json(links) if chosen != TEXT else file_text(links, zone))
        case TermLinks():
            out = (
                about_json(links)
                if chosen != TEXT
                else term_head(links.name, store, zone) + term_about_text(links, zone)
            )
            return Said(out, _warned(links, item))
        case _ as unreachable:
            assert_never(unreachable)


def _warned(links: TermLinks, term: str) -> str:
    """One warning line for each module of the term that is not valid Python."""
    return "".join(
        f"fgraph: warning: {path} is not valid Python: left out of the model of {term}\n"
        for path in links.unread
    )
