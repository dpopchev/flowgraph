"""The text of one knowledge line of an item, as fgraph show, about and brief word it."""

from flowgraph.knowledge.day import utc_day
from flowgraph.knowledge.model import (
    KnowledgeRow,
    about_text,
    governs_text,
    line_ref,
    mark_text,
)


def line_text(item: str, place: int, row: KnowledgeRow) -> str:
    """The line at that place of the item: kind, day, ref and text, then its mark, terms, files.

    It has no end of line; the ref is the one fgraph knowledge lists.
    """
    return (
        f"{row.kind}  {utc_day(row.noted)}  {line_ref(item, place)}  {row.text}"
        f"{mark_text(row.mark)}{about_text(row.about)}{governs_text(row.governs)}"
    )
