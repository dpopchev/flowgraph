"""The Risks of a record that status lists, read from the store apart from the rows it lists.

An open Risk is in Backlog and is no line of it: it is read here, never as a row of the Backlog,
so no count, no queue and no next to start ever holds it (F-0055, S-0318).
"""

from flowgraph.risk import RISK
from flowgraph.status.rows import BACKLOG
from flowgraph.store.store import Store
from flowgraph.work_item import WorkItemRow


def risk_rows(store: Store) -> list[WorkItemRow]:
    """The row of every Risk of the record, by number."""
    return store.find_work_item_rows(RISK)


def open_risks(store: Store) -> list[WorkItemRow]:
    """The Risks in Backlog, in the order they were filed."""
    held = (row for row in risk_rows(store) if row.state == BACKLOG)
    return sorted(held, key=lambda row: row.created)
