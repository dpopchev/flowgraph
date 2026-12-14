"""What fgraph about says of one id: its answer, and a warning for each module left out (S-0294)."""

from datetime import UTC, tzinfo
from pathlib import Path

from flowgraph.about.document import TEXT
from flowgraph.about.links import TermLinks
from flowgraph.about.view import about_item, about_links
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

    The warning goes on the error stream whatever the format, so the JSON stays the JSON alone.
    Raises what `about_item` raises, before anything is warned.
    """
    out = about_item(item, store, directory, open_git, record, format_, zone)
    links = about_links(item, store, directory, open_git, record)
    unread = links.unread if isinstance(links, TermLinks) else []
    return Said(
        out,
        "".join(
            f"fgraph: warning: {path} is not valid Python: left out of the model of {item}\n"
            for path in unread
        ),
    )
