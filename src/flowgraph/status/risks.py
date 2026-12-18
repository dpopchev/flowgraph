"""The Risks of a record that status lists, read from the store apart from the rows it lists.

An open Risk is in Backlog and is no line of it: it is read here, never as a row of the Backlog,
so no count, no queue and no next to start ever holds it (F-0055, S-0318).
"""

from collections.abc import Sequence

from flowgraph.risk import RISK
from flowgraph.status.buckets import BUCKETS, COMPLETED_BUCKET, REMOVED_BUCKET
from flowgraph.status.rows import BACKLOG
from flowgraph.store.store import Store
from flowgraph.work_item import WorkItemRow

# The heading of the block; the key of the JSON that holds the same Risks is `risks`.
RISKS_HEADING = "Risks"


def risk_rows(store: Store) -> list[WorkItemRow]:
    """The row of every Risk of the record, by number."""
    return store.find_work_item_rows(RISK)


def open_risks(store: Store) -> list[WorkItemRow]:
    """The Risks in Backlog, in the order they were filed."""
    held = (row for row in risk_rows(store) if row.state == BACKLOG)
    return sorted(held, key=lambda row: row.created)


def risks_under(store: Store, feature: str) -> list[WorkItemRow]:
    """The Risks under the Feature of that id, neither completed nor removed, as they were filed."""
    held = (
        row
        for row in risk_rows(store)
        if row.parent == feature and row.state not in {COMPLETED_BUCKET, REMOVED_BUCKET}
    )
    return sorted(held, key=lambda row: row.created)


def risk_bucket(row: WorkItemRow) -> str:
    """The bucket a work item of that state is listed in: backlog, or in-progress when started."""
    return next(name for name, states in BUCKETS if row.state in states)


def risks_with_buckets_text(risks: Sequence[WorkItemRow]) -> str:
    """The block of the Risks under a Feature: `Risks (n)` and a line `id  title  bucket` each."""
    if not risks:
        return ""
    lines = "".join(f"  {r.id}  {r.title}  {risk_bucket(r)}\n" for r in risks)
    return f"{RISKS_HEADING} ({len(risks)})\n{lines}"


def risks_text(risks: Sequence[WorkItemRow], top: int | None = None) -> str:
    """The block of the open Risks: `Risks (n)` and a line `id  title` each; none for no Risk.

    The heading counts every Risk; the lines are the first `top` as filed, then `  ... N more`
    for the N left out; with no top every Risk is listed.
    """
    if not risks:
        return ""
    shown = risks if top is None else risks[:top]
    lines = "".join(f"  {r.id}  {r.title}\n" for r in shown)
    more = f"  ... {len(risks) - len(shown)} more\n" if len(shown) < len(risks) else ""
    return f"{RISKS_HEADING} ({len(risks)})\n{lines}{more}"
