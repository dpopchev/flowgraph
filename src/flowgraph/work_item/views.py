"""The views of a work item: the plain data a view reads from the record, a row and a detail."""

from dataclasses import dataclass, field
from datetime import datetime

from flowgraph.criterion import CriterionPart
from flowgraph.knowledge import KnowledgeRow
from flowgraph.task import TaskRow
from flowgraph.work_item.flow import FlowTimes
from flowgraph.work_item.progress import ProgressRow


@dataclass
class DependsRow:
    """A work item another one depends on as plain data: its id, and the bucket it is listed in.

    The bucket is empty where it is not read from the record, as in the file of the item.
    """

    id: str
    bucket: str = ""


@dataclass
class CaseRow:
    """One case of a Then stated in cases as plain data: its input and its output."""

    input: str
    output: str


@dataclass
class VerifiedRow:
    """The answer of the closing of a completed work item as plain data: the answer, the text
    the run printed and the time."""

    answer: str
    text: str
    on: datetime


@dataclass
class WorkItemRow:
    """One work item as plain data, as a view reads it from the record.

    A started time while started or blocked, the agent it is handed to once started, when it is,
    its block reason and what it waits on while blocked, a completed time and the commit it has
    once completed, a removed time and a reason once removed. Its created time orders the
    work items of the Backlog nobody placed, its started time those of InProgress, its completed
    time those of Completed, its removed time those of Removed. Its Tasks are in
    the order written, each with its own state. The ids it depends on and the one it
    was filed during and the one it amends are as written, and so is the one that supersedes
    it once removed. The answer of its closing once verified, yes or no, is empty before. The ids
    it waits for are those it depends on that are not completed, set by
    the view that lists the Backlog and empty where it is not read from the whole record. It is
    the next to start when it is the first line of the Backlog its start would take, set there too.
    It realizes the place of the criterion of its Feature it names, None for none. The age its
    branch is older than, as `development.branch_max` writes it, is set by the store that reads
    the clock and empty where no age is set. The terms it is about are as written, empty for none.
    Its started time stays once completed. Its times of the flow are set by the store that reads
    the clock, none where it sets none. Its external name, the name of its counterpart in the
    tracker, is none before it has one.
    """

    id: str
    title: str
    state: str
    commit: str = ""
    reason: str = ""
    parent: str = ""
    realizes: int | None = field(default=None, kw_only=True)
    complexity: str = field(default="", kw_only=True)
    created: datetime = field(kw_only=True)
    started: datetime | None = field(default=None, kw_only=True)
    agent: str = field(default="", kw_only=True)
    block_reason: str = field(default="", kw_only=True)
    waiting_on: str = field(default="", kw_only=True)
    completed: datetime | None = field(default=None, kw_only=True)
    removed: datetime | None = field(default=None, kw_only=True)
    tasks: list[TaskRow] = field(default_factory=list[TaskRow], kw_only=True)
    depends_on: list[str] = field(default_factory=list[str], kw_only=True)
    filed_during: str = field(default="", kw_only=True)
    superseded_by: str = field(default="", kw_only=True)
    amends: str = field(default="", kw_only=True)
    verified: str = field(default="", kw_only=True)
    answer: str = field(default="", kw_only=True)
    waits_for: list[str] = field(default_factory=list[str], kw_only=True)
    next_to_start: bool = field(default=False, kw_only=True)
    branch_older_than: str = field(default="", kw_only=True)
    started_days: int | None = field(default=None, kw_only=True)
    flow: FlowTimes | None = field(default=None, kw_only=True)
    about: list[str] = field(default_factory=list[str], kw_only=True)
    external_name: str | None = field(default=None, kw_only=True)


@dataclass
class WorkItemDetail:
    """One work item with its criterion and its Tasks as plain data, as a view reads it whole.

    The parts of its criterion are those its kind states; the others are empty, its invariants and
    its cases none where it states none, and so its options and its measures. Its reason and
    what it waits on while it is blocked; its reason alone once it is removed; both empty
    otherwise. What it realizes is the place of the criterion of its Feature, and what is
    realized the text of that criterion, set by the view that reads the Feature: empty where it
    is not read or the Feature has none of that number. Its external name is none before it has
    one.
    """

    id: str
    title: str
    state: str
    description: str
    tasks: list[TaskRow]
    given: str = ""
    when: str = ""
    then: str = ""
    invariants: list[str] | None = None
    cases: list[CaseRow] | None = None
    observed: str = ""
    expected: str = ""
    steps: str = ""
    test: str = ""
    seen_on: str = ""
    hypothesis: str = ""
    decision: str = ""
    answer: str = ""
    trigger: str = ""
    impact: str = ""
    response: str = ""
    options: list[str] | None = None
    measures: list[str] | None = None
    commit: str = ""
    agent: str = ""
    reason: str = ""
    waiting_on: str = ""
    parent: str = ""
    realizes: int | None = None
    realized: str = ""
    complexity: str = ""
    knowledge: list[KnowledgeRow] = field(default_factory=list[KnowledgeRow])
    depends_on: list[DependsRow] = field(default_factory=list[DependsRow])
    filed_during: str = ""
    filed_here: list[str] = field(default_factory=list[str])
    superseded_by: str = ""
    supersedes: list[str] = field(default_factory=list[str])
    amends: str = ""
    amended_by: list[str] = field(default_factory=list[str])
    about: list[str] = field(default_factory=list[str])
    verified: VerifiedRow | None = None
    progress: list[ProgressRow] = field(default_factory=list[ProgressRow])
    external_name: str | None = None


# The parts a detail states by name, in the order `fgraph show` prints them: the options, the
# measures, the invariants and the cases are held apart in a detail of their own.
APART = frozenset(
    {CriterionPart.OPTIONS, CriterionPart.MEASURES, CriterionPart.INVARIANTS, CriterionPart.CASES}
)
CRITERION_PARTS = tuple(part for part in CriterionPart if part not in APART)


def cases_stated(detail: WorkItemDetail) -> list[dict[str, str]] | None:
    """The cases of a work item as input and output by name; none where it states no cases."""
    if detail.cases is None:
        return None
    return [{"input": each.input, "output": each.output} for each in detail.cases]


def criterion_stated(detail: WorkItemDetail) -> dict[str, str]:
    """The parts of the criterion of a work item by name, in order; an unstated part is empty."""
    return {part: getattr(detail, part) for part in CRITERION_PARTS}
