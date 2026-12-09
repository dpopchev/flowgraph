"""The planning moves of fgraph mcp beside the adds (src/flowgraph/mcp/adds.py): amend, remove and
reorder.

Each is the command of its name run in the directory the call names and written where fgraph
writes it; a text is given as --option=value, as src/flowgraph/mcp/moves.py explains.
"""

from pydantic import Field

from flowgraph.mcp.moves import ItemArguments
from flowgraph.mcp.tools import Tool

ID = "the id of the work item, of the Feature or of the Task"
NONE = "; none takes them away"
ONCE = ", once per value, in place of its own"


class AmendArguments(ItemArguments):
    """The arguments of amend: the parts of the item rewritten, each by its own option."""

    title: str | None = Field(default=None, description="what is true once it is completed")
    description: str | None = Field(default=None, description="free text; a blank one clears it")
    output: str | None = Field(default=None, description="the expected output, of a Task")
    check: str | None = Field(
        default=None,
        description="the command that checks it, of a Task; refused with the development off",
    )
    complexity: str | None = Field(
        default=None, description="low, medium or high, in Backlog alone"
    )
    criterion: list[str] = Field(
        default_factory=list,
        description="what the user experiences, of a Feature" + ONCE,
    )
    given: str | None = Field(default=None, description="the initial state")
    when: str | None = Field(default=None, description="the action")
    then: str | None = Field(default=None, description="the expected state")
    observed: str | None = Field(default=None, description="what happens, of a Bug")
    expected: str | None = Field(default=None, description="what we wish to see, of a Bug")
    steps: str | None = Field(default=None, description="the steps that reproduce it, of a Bug")
    seen_on: str | None = Field(
        default=None, description="what it was seen on, of a Bug; with steps for one filed before"
    )
    hypothesis: str | None = Field(default=None, description="the question, of a Spike")
    parent: str | None = Field(
        default=None, description="the Feature to put it under, or none to stand alone"
    )
    realizes: str | None = Field(default=None, description="the criterion it realizes: N or none")
    depends_on: list[str] = Field(
        default_factory=list, description="a work item it waits for" + ONCE + NONE
    )
    about: list[str] = Field(default_factory=list, description="a term it is about" + ONCE + NONE)
    means: str | None = Field(
        default=None, description="the new meaning of a term, in place; the term alone"
    )
    name: str | None = Field(
        default=None, description="the new name of a term, everything about it following"
    )
    deviation: str | None = Field(
        default=None,
        description="the change to what a started item was agreed to do; needed to amend one"
        " once started, kept on it as a line",
    )


class RemoveArguments(ItemArguments):
    """The arguments of remove: why the item is removed and what supersedes it."""

    reason: str | None = Field(default=None, description="why it is removed")
    superseded_by: str | None = Field(
        default=None,
        description="the work item that supersedes it, in place of the reason or beside it",
    )


class ReorderArguments(ItemArguments):
    """The arguments of reorder: the item of the Backlog the first goes before."""

    before: str = Field(description="the id of the work item or of the Feature to go before")


def _options(given: ItemArguments) -> list[str]:
    """Each option set, in field order: a list once per value, none when unset or empty."""
    argv: list[str] = []
    for name in type(given).model_fields:
        if name in ("directory", "id"):
            continue
        value = getattr(given, name)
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
        "Rewrite parts of a work item, a Feature or a Task: in Backlog, or started with its"
        " deviation; or the meaning of a term, in place, or the name of a term; it answers with"
        " the line fgraph amend prints",
        AmendArguments,
        _amend,
    ),
    Tool(
        "remove",
        "Remove a work item, a Task, a Feature or a term, kept with its reason; it answers with the"
        " line fgraph remove prints",
        RemoveArguments,
        _remove,
    ),
    Tool(
        "reorder",
        "Put a work item or a Feature of the Backlog before another; it answers with the line"
        " fgraph reorder prints",
        ReorderArguments,
        _reorder,
    ),
)
