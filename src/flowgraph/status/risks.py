"""The Risks of a record that status lists, read from the store apart from the rows it lists.

An open Risk is in Backlog and is no line of it: it is read here, never as a row of the Backlog,
so no count, no queue and no next to start ever holds it (F-0055, S-0318).
"""

from collections.abc import Sequence

from flowgraph.risk import RISK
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


def risks_text(risks: Sequence[WorkItemRow]) -> str:
    """The block of the open Risks: `Risks (n)` and a line `id  title` each; none for no Risk."""
    if not risks:
        return ""
    return f"{RISKS_HEADING} ({len(risks)})\n" + "".join(f"  {r.id}  {r.title}\n" for r in risks)
