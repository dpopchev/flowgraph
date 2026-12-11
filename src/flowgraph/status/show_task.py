"""The rows of one Task as fgraph show lists them, and the text and JSON of the Task of an id.

A work item lists each of its Tasks by these rows; the Task of an id is shown with its work item,
its state, then the same rows.
"""

from collections.abc import Iterable
from datetime import UTC, tzinfo

from flowgraph.knowledge import zoned_day
from flowgraph.status.buckets import BACKLOG_BUCKET, BUCKETS
from flowgraph.status.field import field_line
from flowgraph.status.show_document import canonical_text, task_part
from flowgraph.task import TaskRow
from flowgraph.work_item import BLOCKED, ProgressRow, WorkItemDetail


def task_rows(
    task: TaskRow, progress: Iterable[ProgressRow], zone: tzinfo = UTC
) -> list[tuple[str, str]]:
    """The labelled rows of one Task: its bucket once it has left Backlog, then its facts."""
    bucket = next(name for name, states in BUCKETS if task.state in states)
    rows: list[tuple[str, str]] = []
    if task.state == BLOCKED:
        rows += [
            ("bucket", f"{bucket}, blocked"),
            ("reason", task.reason),
            ("waiting on", task.waiting_on),
        ]
    elif bucket != BACKLOG_BUCKET:
        rows.append(("bucket", bucket))
        if task.reason:
            rows.append(("reason", task.reason))
    if task.commit:
        rows.append(("commit", task.commit))
    rows.append(("expected output", task.expected_output))
    if task.check:
        rows.append(("check", task.check))
    if task.guard:
        rows.append(("guard", "yes"))
    if task.description:
        rows.append(("description", task.description))
    rows += [
        ("progress", f"{zoned_day(line.noted, zone)}  {line.text}")
        for line in progress
        if line.task == task.id
    ]
    return rows


def task_text(work_item: WorkItemDetail, task: TaskRow, zone: tzinfo = UTC) -> str:
    """The Task of an id: its title, its work item and state, then its rows, one fact per line."""
    rows = [
        ("work item", f"{work_item.id}  {work_item.title}"),
        ("state", task.state),
        *task_rows(task, work_item.progress, zone),
    ]
    return "".join(
        [
            f"{task.id}  {task.title}\n",
            *(field_line(label, value, width=17) for label, value in rows),
        ]
    )


def task_json(work_item: WorkItemDetail, task: TaskRow) -> str:
    """The Task of an id as a JSON document, with the id of its work item under work_item."""
    return canonical_text({**task_part(task, work_item.progress), "work_item": work_item.id})
