"""The Task tables of a work item file: one per Task, told apart by its state line."""

from typing import Annotated, Literal, assert_never

from pydantic import BaseModel, ConfigDict, Field

from flowgraph.criterion import evidence_written
from flowgraph.held.file import evidence_primitives
from flowgraph.held.held_time import HeldTime
from flowgraph.task import (
    BlockedTask,
    CompletedTask,
    Guard,
    NoCheck,
    RedFirst,
    RemovedTask,
    StartedTask,
    Task,
    TaskRow,
    TaskState,
    blocked_task,
    completed_task,
    make_task,
    parse_task_id,
    removed_task,
    started_task,
    task_id_text,
    task_state_name,
)


class TaskFile(BaseModel):
    """One table of the tasks of a work item file: a Task in Backlog."""

    model_config = ConfigDict(extra="forbid")

    id: str
    state: Literal["backlog"]
    title: str
    description: str = ""
    check: str | None = None
    guard: bool = False
    expected_output: str
    created: HeldTime


class StartedTaskFile(BaseModel):
    """One table of the tasks of a started work item file: a started Task."""

    model_config = ConfigDict(extra="forbid")

    id: str
    state: Literal["started"]
    title: str
    description: str = ""
    check: str | None = None
    guard: bool = False
    expected_output: str
    created: HeldTime
    started: HeldTime


class BlockedTaskFile(BaseModel):
    """One table of the tasks of a started work item file: a blocked Task, with its block."""

    model_config = ConfigDict(extra="forbid")

    id: str
    state: Literal["blocked"]
    title: str
    description: str = ""
    check: str | None = None
    guard: bool = False
    expected_output: str
    created: HeldTime
    started: HeldTime
    since: HeldTime
    reason: str
    waiting_on: str


class CompletedTaskFile(BaseModel):
    """One table of the tasks of a work item file: a completed Task, with the commit it has."""

    model_config = ConfigDict(extra="forbid")

    id: str
    state: Literal["completed"]
    title: str
    description: str = ""
    check: str | None = None
    guard: bool = False
    expected_output: str
    created: HeldTime
    started: HeldTime
    completed: HeldTime
    commit: str = ""


class RemovedTaskFile(BaseModel):
    """One table of the tasks of a work item file: a removed Task, with its reason."""

    model_config = ConfigDict(extra="forbid")

    id: str
    state: Literal["removed"]
    title: str
    description: str = ""
    check: str | None = None
    guard: bool = False
    expected_output: str
    created: HeldTime
    removed: HeldTime
    reason: str


# One table of the tasks of a work item file past Backlog, told apart by its state line.
HeldTask = Annotated[
    TaskFile | StartedTaskFile | BlockedTaskFile | CompletedTaskFile | RemovedTaskFile,
    Field(discriminator="state"),
]

# One table of the tasks of a completed work item file: a completed Task or a removed one.
DoneTask = Annotated[CompletedTaskFile | RemovedTaskFile, Field(discriminator="state")]

# A table of a removed work item file: a Task in Backlog, a completed one or a removed one.
KeptTask = Annotated[TaskFile | CompletedTaskFile | RemovedTaskFile, Field(discriminator="state")]


# A Task table of a work item file, in any state.
AnyTaskFile = TaskFile | StartedTaskFile | BlockedTaskFile | CompletedTaskFile | RemovedTaskFile


def task_primitives(task: TaskState) -> dict[str, object]:
    """The Task as the primitives its table holds; a description or a check only when it has one."""
    described = {"description": task.description} if task.description else {}
    match task.check:
        case RedFirst(command):
            checked: dict[str, object] = {"check": command}
        case Guard(command):
            checked = {"check": command, "guard": True}
        case NoCheck():
            checked = {}
        case _ as unchecked:
            assert_never(unchecked)
    match task:
        case Task():
            moves: dict[str, object] = {}
        case StartedTask():
            moves = {"started": task.started}
        case BlockedTask():
            moves = {
                "started": task.started,
                "since": task.since,
                "reason": task.reason,
                "waiting_on": task.waiting_on,
            }
        case CompletedTask():
            moves = {
                "started": task.started,
                "completed": task.completed,
                **evidence_primitives(task.commit),
            }
        case RemovedTask():
            moves = {"removed": task.removed, "reason": task.reason}
        case _ as unreachable:
            assert_never(unreachable)
    return {
        "id": task_id_text(task.id),
        "state": task_state_name(task),
        "title": task.title,
        **described,
        **checked,
        "expected_output": task.expected_output,
        "created": task.created,
        **moves,
    }


def backlog_task(held: AnyTaskFile) -> Task:
    """The Task a validated table holds, as it was in Backlog, built through its constructor."""
    return make_task(
        parse_task_id(held.id),
        held.title,
        held.expected_output,
        held.description,
        held.created,
        held.check,
        held.guard,
    )


def task_held(held: AnyTaskFile) -> TaskState:
    """The Task a validated table holds, built through the moves that took it to its state."""
    task = backlog_task(held)
    match held:
        case TaskFile():
            return task
        case StartedTaskFile():
            return started_task(task, held.started)
        case BlockedTaskFile():
            begun = started_task(task, held.started)
            return blocked_task(begun, held.reason, held.waiting_on, held.since)
        case CompletedTaskFile():
            evidence = evidence_written(held.commit)
            return completed_task(started_task(task, held.started), held.completed, evidence)
        case RemovedTaskFile():
            return removed_task(task, held.reason, held.removed)
        case _ as unreachable:
            assert_never(unreachable)


def task_row(held: AnyTaskFile) -> TaskRow:
    """The Task a validated table holds, as the row a view reads.

    The commit it has once completed; its reason and what it waits on while blocked, its reason
    once removed.
    """
    row = TaskRow(
        held.id,
        held.title,
        held.expected_output,
        held.description,
        held.state,
        check=held.check or "",
        guard=held.guard,
    )
    match held:
        case TaskFile() | StartedTaskFile():
            return row
        case BlockedTaskFile():
            row.reason, row.waiting_on = held.reason, held.waiting_on
            return row
        case CompletedTaskFile():
            row.commit = held.commit
            return row
        case RemovedTaskFile():
            row.reason = held.reason
            return row
        case _ as unreachable:
            assert_never(unreachable)
