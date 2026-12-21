"""The moves of fgraph mcp: the tools an agent moves its work item and its Tasks by.

Each is the command of the same name run in the directory the call names, on main or in the
worktree of the work item, and is written where fgraph writes it (S-0159, docs/domain-model.md,
Persistence, Who writes what; commit is S-0164). A text is given as --option=value, since argparse
reads a text that starts with a dash as an option otherwise (probed on 2026-11-25: fgraph note
S-0001 --finding --x exits 2, --finding=--x is noted).
"""

from typing import ClassVar, Literal

from pydantic import Field

from flowgraph.item.id import id_spelled
from flowgraph.mcp.tools import Tool, ToolArguments, ToolArgumentsError
from flowgraph.risk import is_risk_id

AGENT = "agent name, one word of 32 characters or fewer"
ACCEPTED = (
    "refused: the answer accepted is the developer's to give; "
    "run `fgraph complete {id} --answer accepted --decision TEXT` yourself"
)


class ItemArguments(ToolArguments):
    """The arguments of a move: the directory and the id of the item it moves."""

    words: ClassVar[dict[str, str]] = {"id": "id"}

    id: str


class StartArguments(ToolArguments):
    """The arguments of start: the item to start, or none for the first that can start."""

    words: ClassVar[dict[str, str]] = {"id": "id"}

    id: str | None = Field(
        default=None,
        description="item id; left out, the first Backlog item that can start",
    )
    agent: str | None = Field(default=None, description=AGENT)


class HandArguments(ItemArguments):
    """The arguments of hand: the agent the work item is handed to."""

    agent: str = Field(description=AGENT)


class BlockArguments(ItemArguments):
    """The arguments of block: why the item waits and on whom."""

    reason: str
    waiting_on: str


class NoteArguments(ItemArguments):
    """The arguments of note: the kind of the note, its text and its options."""

    kind: Literal["finding", "decision", "deviation", "progress"]
    text: str
    mark: Literal["standing", "open"] | None = Field(
        default=None,
        description="standing: holds until superseded; open: not settled; none for progress",
    )
    about: list[str] = Field(default_factory=list, description="a term it is about")
    governs: list[str] = Field(default_factory=list, description="a file it governs")
    supersedes: list[str] = Field(
        default_factory=list, description="a line it supersedes, by ref, as S-0001#2"
    )
    side: Literal["project", "process"] | None = Field(default=None, description="its side")


class PlaceArguments(ToolArguments):
    """The arguments of place: the ref of a knowledge line and the side it is placed on."""

    words: ClassVar[dict[str, str]] = {"ref": "ref"}

    ref: str = Field(description="the ref of the line, as S-0001#2")
    side: Literal["project", "process"] = Field(description="the side of the line, set once")


class CommitArguments(ItemArguments):
    """The arguments of commit: the subject of the commit of the work of a Task."""

    message: str = Field(
        description="subject with its type word, as fix: name the gate; the ids are added"
    )


class SyncArguments(ToolArguments):
    """The arguments of sync: none beyond the directory, the worktree it runs in."""


class CompleteArguments(ItemArguments):
    """The arguments of complete: the commit that holds the work."""

    commit: str | None = Field(
        default=None, description="the commit of its work; needed with the development on"
    )
    decision: str | None = None
    answer: str | None = None
    about: list[str] = Field(default_factory=list)
    governs: list[str] = Field(default_factory=list)


def _start(given: StartArguments) -> list[str]:
    return [
        "start",
        *([given.id] if given.id is not None else []),
        *([f"--agent={given.agent}"] if given.agent is not None else []),
    ]


def _hand(given: HandArguments) -> list[str]:
    return ["hand", given.id, f"--agent={given.agent}"]


def _block(given: BlockArguments) -> list[str]:
    return ["block", given.id, f"--reason={given.reason}", f"--waiting-on={given.waiting_on}"]


def _unblock(given: ItemArguments) -> list[str]:
    return ["unblock", given.id]


def _note(given: NoteArguments) -> list[str]:
    return [
        "note",
        given.id,
        f"--{given.kind}={given.text}",
        *([f"--mark={given.mark}"] if given.mark is not None else []),
        *([f"--side={given.side}"] if given.side is not None else []),
        *[f"--about={term}" for term in given.about],
        *[f"--governs={path}" for path in given.governs],
        *[f"--supersedes={ref}" for ref in given.supersedes],
    ]


def _place(given: PlaceArguments) -> list[str]:
    return ["place", f"--side={given.side}", given.ref]


def _commit(given: CommitArguments) -> list[str]:
    return ["commit", given.id, f"--message={given.message}"]


def _complete(given: CompleteArguments) -> list[str]:
    if given.answer == "accepted" and is_risk_id(id_spelled(given.id)):
        raise ToolArgumentsError(ACCEPTED.format(id=given.id))
    return [
        "complete",
        given.id,
        *([f"--commit={given.commit}"] if given.commit is not None else []),
        *([f"--decision={given.decision}"] if given.decision is not None else []),
        *([f"--answer={given.answer}"] if given.answer is not None else []),
        *[f"--about={term}" for term in given.about],
        *[f"--governs={path}" for path in given.governs],
    ]


def _sync(given: SyncArguments) -> list[str]:
    return ["sync"]


CHECK_RUNS = "; its check runs with the environment of the server, which a call cannot set"

MOVE_TOOLS = (
    Tool(
        "start",
        "Start a work item or a Task; with no id, the first work item that can start",
        StartArguments,
        _start,
    ),
    Tool("hand", "Hand a started work item to an agent", HandArguments, _hand),
    Tool("block", "Block a work item or a Task, with its reason", BlockArguments, _block),
    Tool("unblock", "Unblock a work item or a Task", ItemArguments, _unblock),
    Tool(
        "note",
        "Note a finding, decision, deviation or progress of an item, with its mark, terms, files"
        " and supersedes",
        NoteArguments,
        _note,
    ),
    Tool(
        "place",
        "Set the side of a knowledge line, project or process, once; a line holding its side is "
        "refused",
        PlaceArguments,
        _place,
    ),
    Tool(
        "commit",
        "Commit the files of a started Task its brief names; ends with the sha complete takes"
        + CHECK_RUNS,
        CommitArguments,
        _commit,
    ),
    Tool(
        "complete",
        "Complete a Task at the commit of its work, refused when its check fails, a work item once "
        "its Tasks are completed, a Feature, or a Risk by its answer and decision" + CHECK_RUNS,
        CompleteArguments,
        _complete,
    ),
    Tool("sync", "Merge main into the branch of a started work item", SyncArguments, _sync),
)
