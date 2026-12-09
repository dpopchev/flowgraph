"""The live lines that are not open: what the reads of a file list under Governed by (B-0115#4).

A view: it reads entries as plain data and changes nothing.
"""

from collections.abc import Iterable

from flowgraph.across.knowledge_list import KnowledgeEntry, live_entries
from flowgraph.knowledge.model import OPEN, mark_name


def settled(entries: Iterable[KnowledgeEntry]) -> list[KnowledgeEntry]:
    """The live entries whose mark is not open, in the order given.

    A line that is open is a question, not a rule: a line of no mark stays and an open one does
    not.
    """
    return [entry for entry in live_entries(entries) if entry.mark != mark_name(OPEN)]
