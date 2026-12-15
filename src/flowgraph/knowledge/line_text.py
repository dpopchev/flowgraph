"""The text of one knowledge line of an item, as fgraph show, about and brief word it."""

from datetime import UTC, tzinfo

from flowgraph.knowledge.day import zoned_day
from flowgraph.knowledge.ends import about_text, governs_text, mark_text, side_text
from flowgraph.knowledge.model import KnowledgeRow, line_ref


def line_text(item: str, place: int, row: KnowledgeRow, zone: tzinfo = UTC) -> str:
    """The line at that place of the item: kind, day, ref and text, then its mark, terms, files.

    It has no end of line; the ref is the one fgraph knowledge lists; the day is in the zone.
    """
    return (
        f"{row.kind}  {zoned_day(row.noted, zone)}  {line_ref(item, place)}  {row.text}"
        f"{mark_text(row.mark)}{side_text(row.side)}{about_text(row.about)}"
        f"{governs_text(row.governs)}"
    )
