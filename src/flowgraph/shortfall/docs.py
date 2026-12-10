"""The docs that no live standing line governs: a pure reader of the lines and a listing of docs.

A doc is governed by a line that names its path or a folder above it. The lines are given live and
standing by the shell; the docs are given as a listing, so the reader touches no disk.
"""

from collections.abc import Iterable
from dataclasses import dataclass

from flowgraph.across.knowledge_governed import governed_by
from flowgraph.across.knowledge_list import KnowledgeEntry
from flowgraph.shortfall.model import Finding


@dataclass(frozen=True)
class Doc:
    """A doc of the repository: its path from the top of the work tree, and its first heading."""

    path: str
    title: str


def docs_no_standing_line(entries: Iterable[KnowledgeEntry], docs: Iterable[Doc]) -> list[Finding]:
    """One finding per doc that none of the entries governs, by its path, in path order.

    The entries are the live standing lines; a folder an entry governs reaches each doc under it.
    The title is empty for a doc with no heading.
    """
    lines = list(entries)
    return [
        Finding(doc.path, None, doc.title)
        for doc in sorted(docs, key=lambda each: each.path)
        if not any(governed_by(entry, [doc.path]) for entry in lines)
    ]
