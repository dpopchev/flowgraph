"""The reads of fgraph mcp: the tools that print a view of the record as JSON and write nothing."""

from typing import Literal

from pydantic import Field

from flowgraph.mcp.tools import Tool, ToolArguments


class StatusArguments(ToolArguments):
    """The arguments of status: whether to list the whole Backlog."""

    backlog: bool = Field(default=False, description="true for the whole Backlog")


class BriefArguments(ToolArguments):
    """The arguments of brief: the id of a work item."""

    id: str = Field(description="work item id, as S-0001")
    not_named: bool = Field(
        default=False,
        description="true for the changed files its started Task does not name, not the brief",
    )


class ShowArguments(ToolArguments):
    """The arguments of show: the id of a work item or of a Feature, the name of a term or the ref
    of a knowledge line."""

    id: str = Field(description="work item or Feature id, term name or knowledge ref, as S-0001#2")


class AboutArguments(ToolArguments):
    """The arguments of about: the id of a work item or of a Feature, a term or a file."""

    id: str | list[str] = Field(
        description="work item or Feature id, term name or file path; a list of ids, with "
        "through true"
    )
    through: bool = Field(
        default=False, description="true to leave out touched_by, the history of a file"
    )


class KnowledgeArguments(ToolArguments):
    """The arguments of knowledge: the options of fgraph knowledge, each one optional."""

    kind: Literal["finding", "decision", "deviation"] | None = Field(
        default=None, description="one kind alone"
    )
    about: str | None = Field(default=None, description="one term alone")
    search: str | None = Field(default=None, description="lines holding this text, in any case")
    live: bool = Field(default=False, description="true for lines no later line supersedes")
    unreached: bool = Field(
        default=False,
        description="true for live standing lines governing no file and about no term",
    )
    mark: Literal["standing", "open"] | None = Field(default=None, description="one mark alone")


def _status(arguments: StatusArguments) -> list[str]:
    if arguments.backlog:
        return ["status", "--backlog", "--format", "json", "--short"]
    return ["status", "--format", "json", "--short"]


def _brief(arguments: BriefArguments) -> list[str]:
    command = ["brief", arguments.id, "--format", "json"]
    return [*command, "--not-named"] if arguments.not_named else command


def _show(arguments: ShowArguments) -> list[str]:
    return ["show", arguments.id, "--format", "json"]


def _knowledge(arguments: KnowledgeArguments) -> list[str]:
    texts = (("kind", arguments.kind), ("about", arguments.about), ("search", arguments.search))
    return [
        "knowledge",
        "--format",
        "json",
        *[f"--{name}={text}" for name, text in texts if text is not None],
        *(["--live"] if arguments.live else []),
        *(["--unreached"] if arguments.unreached else []),
        *([f"--mark={arguments.mark}"] if arguments.mark is not None else []),
    ]


def _about(arguments: AboutArguments) -> list[str]:
    ids = [arguments.id] if isinstance(arguments.id, str) else arguments.id
    command = ["about", *ids, "--format", "json"]
    return [*command, "--through"] if arguments.through else command


def _context(_: ToolArguments) -> list[str]:
    return ["context"]


def _shortfall(_: ToolArguments) -> list[str]:
    return ["shortfall", "--format", "json"]


STATUS = Tool(
    "status",
    "List the items of the record by bucket, each with its count and first items, no Tasks; "
    "with backlog true, the whole Backlog; from a worktree, the record of main",
    StatusArguments,
    _status,
)

BRIEF = Tool(
    "brief",
    "Print the brief of a work item; with not_named true, the changed files its started Task "
    "does not name",
    BriefArguments,
    _brief,
)

SHOW = Tool(
    "show",
    "Print a work item, a Feature, a term or one knowledge line by its ref",
    ShowArguments,
    _show,
)

KNOWLEDGE = Tool(
    "knowledge",
    "List the knowledge lines of the record, each option narrowing the list; live and mark "
    "standing give the live standing lines alone",
    KnowledgeArguments,
    _knowledge,
)

ABOUT = Tool(
    "about",
    "List the links of a work item, a Feature, a term or a file; with through true, the "
    "governing lines and terms of a file with no touched_by; id may be a list of ids",
    AboutArguments,
    _about,
)

CONTEXT = Tool(
    "context",
    "Print the context for a session start: the status, term names, standing lines and open "
    "questions",
    ToolArguments,
    _context,
)

SHORTFALL = Tool(
    "shortfall",
    "List shortfall by kind: item-about-no-term, term-nothing-is-about, "
    "standing-line-no-file-no-term, standing-line-path-gone",
    ToolArguments,
    _shortfall,
)

READ_TOOLS = (STATUS, BRIEF, SHOW, KNOWLEDGE, ABOUT, CONTEXT, SHORTFALL)
