"""The planning moves of fgraph mcp beside the adds (src/flowgraph/mcp/adds.py): amend, remove and
reorder.

Each is the command of its name run in the directory the call names and written where fgraph
writes it; a text is given as --option=value, as src/flowgraph/mcp/moves.py explains.
"""

from pydantic import Field

from flowgraph.mcp.moves import ItemArguments
from flowgraph.mcp.tools import Tool
from flowgraph.mcp.words import ComplexityWord, SideWord

NONE = "; none clears them"


class AmendArguments(ItemArguments):
    """The arguments of amend: the parts of the item rewritten, each by its own option."""

    title: str | None = Field(default=None, description="what is true once done")
    description: str | None = Field(default=None, description="a blank clears it, not a Spike's")
    output: str | None = Field(default=None, description="the expected output, of a Task")
    check: str | None = Field(
        default=None, description="the command that checks it, of a Task, not a Spike's"
    )
    complexity: ComplexityWord | None = Field(
        default=None, description="low, medium or high, in Backlog"
    )
    criterion: list[str] = Field(
        default_factory=list, description="what the user experiences, of a Feature"
    )
    given: str | None = Field(default=None, description="the initial state")
    when: str | None = Field(default=None, description="the action")
    then: str | None = Field(default=None, description="the expected state")
    invariant: list[str] = Field(
        default_factory=list, description="an invariant of a Story, in place of then"
    )
    case: list[str] = Field(
        default_factory=list, description="INPUT=>OUTPUT of a Story, in place of then"
    )
    test: str | None = Field(default=None, description="the failing test as PATH::NAME, of a Bug")
    observed: str | None = Field(default=None, description="what happens, of a Bug")
    expected: str | None = Field(default=None, description="what we wish to see, of a Bug")
    steps: str | None = Field(
        default=None,
        description="the commands that reproduce it from an empty repository, of a Bug",
    )
    seen_on: str | None = Field(
        default=None, description="a version or a commit sha it was seen on, of a Bug"
    )
    trigger: str | None = None
    impact: str | None = None
    response: str | None = Field(default=None, description="a blank clears it")
    hypothesis: str | None = Field(default=None, description="the question, of a Spike")
    option: list[str] = Field(default_factory=list)
    measure: list[str] = Field(default_factory=list)
    parent: str | None = Field(default=None, description="the Feature to put it under, or none")
    realizes: str | None = Field(default=None, description="the criterion it realizes: N or none")
    depends_on: list[str] = Field(
        default_factory=list, description="a work item it waits for" + NONE
    )
    about: list[str] = Field(default_factory=list, description="a term it is about" + NONE)
    means: str | None = Field(default=None, description="the new meaning of a term")
    name: str | None = Field(default=None, description="the new name of a term")
    side: SideWord | None = Field(default=None, description="project or process")
    category: str | None = Field(
        default=None, description="workflow, activity, actor or relation; none takes it back"
    )
    deviation: str | None = Field(
        default=None,
        description="the change to what a started item was agreed to do; needed once started",
    )
    guard: bool = Field(default=False, description="the Task is a guard, in Backlog")
    external_name: str | None = Field(default=None, description="AB#123, or none")


class RemoveArguments(ItemArguments):
    """The arguments of remove: why the item is removed, what supersedes it, and the terms and
    files that keep the reason as a decision line."""

    reason: str | None = None
    superseded_by: str | None = None
    about: list[str] = Field(default_factory=list, description="a term the reason is about")
    governs: list[str] = Field(default_factory=list, description="a file the reason governs")


class ReorderArguments(ItemArguments):
    """The arguments of reorder: the item of the Backlog the first goes before."""

    before: str


def _options(given: ItemArguments) -> list[str]:
    """Each option set, in field order: a list once per value, none when unset or empty; a true
    boolean is the bare option, a false one none."""
    argv: list[str] = []
    for name in type(given).model_fields:
        if name in ("directory", "id"):
            continue
        value = getattr(given, name)
        if isinstance(value, bool):
            argv += [f"--{name.replace('_', '-')}"] if value else []
            continue
        values = value if isinstance(value, list) else [] if value is None else [value]
        argv += [f"--{name.replace('_', '-')}={each}" for each in values]
    return argv


def _amend(given: AmendArguments) -> list[str]:
    return ["amend", given.id, *_options(given)]


def _remove(given: RemoveArguments) -> list[str]:
    return ["remove", given.id, *_options(given)]


def _reorder(given: ReorderArguments) -> list[str]:
    return ["reorder", given.id, f"--before={given.before}"]


PLANNING_TOOLS = (
    Tool(
        "amend",
        "Rewrite parts of a work item, a Feature or a Task, in Backlog or started with its"
        " deviation, or the terms of a completed work item; or the meaning of a term or the name"
        " of a term",
        AmendArguments,
        _amend,
    ),
    Tool(
        "remove",
        "Remove a work item, a Task, a Feature or a term, kept with its reason",
        RemoveArguments,
        _remove,
    ),
    Tool(
        "reorder",
        "Put a work item or a Feature of the Backlog before another",
        ReorderArguments,
        _reorder,
    ),
)
