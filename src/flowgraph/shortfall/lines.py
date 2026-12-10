"""The live standing lines that govern no file and are about no term, in any bucket.

A view: it reads the record as plain data and writes nothing.
"""

from collections.abc import Iterable

from flowgraph.across.knowledge_list import KnowledgeEntry, listed_knowledge
from flowgraph.shortfall.model import Finding
from flowgraph.store.store import Store


def bare_entries(entries: Iterable[KnowledgeEntry]) -> list[KnowledgeEntry]:
    """The entries that govern no file and are about no term, in the order given."""
    return [entry for entry in entries if not entry.governs and not entry.about]


def standing_lines_bare(store: Store) -> list[Finding]:
    """The live standing lines that govern no file and are about no term, each by its ref."""
    entries = listed_knowledge(None, None, store, live=True, mark="standing")
    return [Finding(entry.ref, None, entry.text) for entry in bare_entries(entries)]
