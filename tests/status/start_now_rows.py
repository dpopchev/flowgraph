"""The shared rows of the start-now tests: a Story in Backlog, its Tasks and its complexity."""

from datetime import UTC, datetime

from flowgraph.task import TaskRow
from flowgraph.work_item import WorkItemRow

CREATED = datetime(2026, 1, 1, tzinfo=UTC)


def row(
    item: str, waits_for: list[str] | None = None, *, tasks: int = 1, complexity: str = ""
) -> WorkItemRow:
    """A work item in Backlog waiting for those ids, holding that many Tasks and a complexity."""
    return WorkItemRow(
        item,
        "a title",
        "backlog",
        created=CREATED,
        complexity=complexity,
        waits_for=waits_for or [],
        tasks=[TaskRow(f"T-{at:04}", "a task", "an output", "", "todo") for at in range(tasks)],
    )
