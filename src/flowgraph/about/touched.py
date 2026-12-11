"""What a knowledge line touched: the files it governs, the lines that supersede it, and the
started work items whose Tasks name one of those files (S-0177).

It reads plain data and changes nothing.
"""

import json
from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from datetime import UTC, tzinfo

from flowgraph.about.document import entry_part
from flowgraph.across.knowledge_list import KnowledgeEntry
from flowgraph.brief.model import named_paths
from flowgraph.knowledge import zoned_day
from flowgraph.status import BUCKETS
from flowgraph.work_item import IN_PROGRESS, WorkItemRow


@dataclass(frozen=True)
class StartedOn:
    """A started or blocked work item and the files of the line its Tasks name."""

    id: str
    bucket: str
    title: str
    names: tuple[str, ...]


@dataclass(frozen=True)
class LineTouched:
    """A line, the lines that supersede it and the started work items on its files."""

    line: KnowledgeEntry
    superseded_by: tuple[KnowledgeEntry, ...]
    started: tuple[StartedOn, ...]


def line_touched(
    ref: str, entries: Sequence[KnowledgeEntry], rows: Iterable[WorkItemRow]
) -> LineTouched | None:
    """What the line of that ref touched; None when no entry holds the ref.

    The lines that supersede it come in the order given. A row started or blocked is listed with
    the files of the line its Tasks name, every Task read, completed ones too, when it names any.
    """
    line = next((entry for entry in entries if entry.ref == ref), None)
    if line is None:
        return None
    superseded_by = tuple(entry for entry in entries if ref in entry.supersedes)
    started = tuple(
        StartedOn(row.id, bucket_of(row.state), row.title, tuple(names))
        for row in rows
        if row.state in IN_PROGRESS
        if (names := named_paths(line.governs, row.tasks))
    )
    return LineTouched(line, superseded_by, started)


def touched_text(touched: LineTouched, zone: tzinfo = UTC) -> str:
    """The line, then what supersedes it, the files it governs and the work items on them.

    A heading with nothing under it is left out. The day of a line is in the zone.
    """
    line = touched.line
    parts: list[tuple[str, list[str]]] = [
        (
            "superseded by",
            [
                f"{each.ref}  {zoned_day(each.noted, zone)}  {each.text}"
                for each in touched.superseded_by
            ],
        ),
        ("governs", list(line.governs)),
        (
            "started on them",
            [
                f"{each.id}  {each.bucket}  {each.title}  (names {', '.join(each.names)})"
                for each in touched.started
            ],
        ),
    ]
    held = "".join(
        f"  {heading} ({len(rows)})\n{''.join(f'    {row}\n' for row in rows)}"
        for heading, rows in parts
        if rows
    )
    return f"{line.ref}  {line.text}\n{held}"


def touched_json(touched: LineTouched) -> str:
    """What the line touched as a JSON document: its seven keys, sorted, a newline at the end."""
    line = touched.line
    document = {
        "governs": list(line.governs),
        "item": line.item,
        "kind": "line",
        "ref": line.ref,
        "started": [
            {"bucket": each.bucket, "id": each.id, "names": list(each.names), "title": each.title}
            for each in touched.started
        ],
        "superseded_by": [entry_part(each) for each in touched.superseded_by],
        "text": line.text,
    }
    return json.dumps(document, indent=2, sort_keys=True) + "\n"


def bucket_of(state: str) -> str:
    """The bucket a work item in that state is listed in."""
    return next(name for name, states in BUCKETS if state in states)
