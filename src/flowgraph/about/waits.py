"""What a work item waits for through depends on, as plain data, as text and as JSON (S-0176).

The JSON is that of about: the keys sorted, an indent of two and a newline, so two runs on one
record print the same bytes.
"""

import json
from dataclasses import dataclass


@dataclass(frozen=True)
class Waiting:
    """A work item waited for, with the work item whose depends on names it."""

    id: str
    bucket: str
    title: str
    via: str


@dataclass(frozen=True)
class Waits:
    """The work item asked about, its kind as about names it (story, upkeep, bug, spike or risk),
    and what it waits for, nearest first."""

    id: str
    kind: str
    title: str
    waits_for: tuple[Waiting, ...]


def waits_text(waits: Waits) -> str:
    """The head of the work item, then what it waits for under one heading, or nothing."""
    head = f"{waits.id}  {waits.title}\n"
    if not waits.waits_for:
        return f"{head}  waits for nothing\n"
    lines = [
        f"    {each.id}  {each.bucket}  {each.title}  (via {each.via})\n"
        for each in waits.waits_for
    ]
    return f"{head}  waits for ({len(waits.waits_for)})\n{''.join(lines)}"


def waits_json(waits: Waits) -> str:
    """The work item and what it waits for as a JSON document: id, kind, title and waits_for."""
    document = {
        "id": waits.id,
        "kind": waits.kind,
        "title": waits.title,
        "waits_for": [
            {"bucket": each.bucket, "id": each.id, "title": each.title, "via": each.via}
            for each in waits.waits_for
        ],
    }
    return json.dumps(document, indent=2, sort_keys=True) + "\n"
