"""The held file of a completed work item, and the answer of its closing a file may hold.

A Risk completed from Backlog holds no started time, and the Tasks it was closed with, removed;
any other item holds a started time and a Task.
"""

from typing import Literal, Self

from pydantic import BaseModel, ConfigDict, Field, PositiveInt, model_validator

from flowgraph.held import AnyCriterionFile, DoneTask, HeldTime, KnowledgeFile
from flowgraph.held.criterion_file import AnsweredHazardFile
from flowgraph.held.task_file import RemovedTaskFile
from flowgraph.work_item.complexity import Complexity
from flowgraph.work_item.depends import RelationsFile
from flowgraph.work_item.progress_file import ProgressTables
from flowgraph.work_item.verification import Verdict


class VerifiedFile(BaseModel):
    """The table of the answer of a closing: the answer, what the run printed and the time."""

    model_config = ConfigDict(extra="forbid")

    answer: Verdict
    text: str
    on: HeldTime


class CompletedItemFile(RelationsFile, ProgressTables, BaseModel):
    """What the file of a completed work item holds: its commit, its Tasks completed or removed.

    The answer of its closing is held once it has one; a file written before holds none. A Risk
    completed from Backlog holds no started time, and no other item holds none.
    """

    model_config = ConfigDict(extra="forbid")

    id: str
    external_name: str | None = Field(default=None, pattern=r"\S")
    state: Literal["completed"]
    title: str
    description: str = ""
    parent: str = ""
    realizes: PositiveInt | None = None
    about: list[str] = []
    complexity: Complexity | None = None
    created: HeldTime
    started: HeldTime | None = None
    completed: HeldTime
    agent: str = ""
    commit: str = ""
    verified: VerifiedFile | None = None
    criterion: AnyCriterionFile
    tasks: list[DoneTask] = []
    knowledge: list[KnowledgeFile] = []

    @model_validator(mode="after")
    def _started_with_its_tasks(self) -> Self:
        """Hold a started time with a Task, and none for a Risk alone, whose Tasks are removed."""
        if self.started is not None and not self.tasks:
            raise ValueError("a completed item that was started holds at least one Task")
        kept = all(isinstance(task, RemovedTaskFile) for task in self.tasks)
        if self.started is None and not (isinstance(self.criterion, AnsweredHazardFile) and kept):
            raise ValueError(
                "only a Risk completed from Backlog holds no started time, and its Tasks removed"
            )
        return self
