"""The reads of fgraph mcp: the tools that print a view of the record as JSON and write nothing."""

from typing import ClassVar, Literal

from pydantic import Field

from flowgraph.mcp.tools import Tool, ToolArguments
from flowgraph.mcp.tracker import TRACKER_READS


class StatusArguments(ToolArguments):
    """The arguments of status: whether to list the whole Backlog."""

    backlog: bool = False


class BriefArguments(ToolArguments):
    """The arguments of brief: the id of a work item."""

    words: ClassVar[dict[str, str]] = {"id": "id"}

    id: str = Field(description="work item id, as S-0001")
    not_named: bool = False


class ShowArguments(ToolArguments):
    """The arguments of show: the id of a work item or of a Feature, the name of a term or the ref
    of a knowledge line."""

    words: ClassVar[dict[str, str]] = {"id": "id"}

    id: str = Field(description="item id, term or knowledge ref, as S-0001#2")


class AboutArguments(ToolArguments):
    """The arguments of about: the id of a work item or of a Feature, a term or a file."""

    words: ClassVar[dict[str, str]] = {"id": "id"}

    id: str | list[str] = Field(description="item id, term or file; a list of ids with through")
    through: bool = Field(
        default=False,
        description="true for what several edges reach; of a term, the live lines about it and "
        "its upper terms, their files and open work items",
    )
    domains: bool = Field(
        default=False,
        description="true, of a term, for its homes in each domain of the source; with id [], "
        "the shapes two domains hold under different names",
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
    side: Literal["project", "process"] | None = Field(default=None, description="one side alone")
    unplaced: bool = Field(default=False, description="true for the lines placed on no side alone")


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
        *([f"--side={arguments.side}"] if arguments.side is not None else []),
        *(["--unplaced"] if arguments.unplaced else []),
    ]


def _about(arguments: AboutArguments) -> list[str]:
    ids = [arguments.id] if isinstance(arguments.id, str) else arguments.id
    command = ["about", *ids, "--format", "json"]
    return [
        *command,
        *(["--through"] if arguments.through else []),
        *(["--domains"] if arguments.domains else []),
    ]


def _context(_: ToolArguments) -> list[str]:
    return ["context"]


def _shortfall(_: ToolArguments) -> list[str]:
    return ["shortfall", "--format", "json"]


STATUS = Tool(
    "status",
    "List the record by bucket, each with its count and first items, no Tasks; "
    "with backlog true, the whole Backlog; from a worktree, main's",
    StatusArguments,
    _status,
)

BRIEF = Tool(
    "brief",
    "Print the brief of a work item; with not_named true, the changed files its Task does not name",
    BriefArguments,
    _brief,
)

SHOW = Tool(
    "show",
    "Print a work item, a Feature, a term or a knowledge line by its ref",
    ShowArguments,
    _show,
)

KNOWLEDGE = Tool(
    "knowledge",
    "List the knowledge lines; live and mark standing give the live standing lines",
    KnowledgeArguments,
    _knowledge,
)

ABOUT = Tool(
    "about",
    "List links of a work item, Feature, term (and model) or file; through true, "
    "of a term, the live lines about it and its upper terms, files and open work items; id may "
    "be a list of ids",
    AboutArguments,
    _about,
)

CONTEXT = Tool(
    "context",
    "Print the session start: status, term names, standing lines and open questions",
    ToolArguments,
    _context,
)

SHORTFALL = Tool(
    "shortfall",
    "List shortfall by kind: item-about-no-term, term-nothing-is-about, "
    "standing-line-no-file-no-term, standing-line-path-gone, doc-no-standing-line, "
    "term-no-module, package-no-term",
    ToolArguments,
    _shortfall,
)

READ_TOOLS = (STATUS, BRIEF, SHOW, KNOWLEDGE, ABOUT, CONTEXT, SHORTFALL, *TRACKER_READS)
