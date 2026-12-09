"""The reads of fgraph mcp: the tools that print a view of the record as JSON and write nothing."""

from typing import Literal

from pydantic import Field

from flowgraph.mcp.tools import Tool, ToolArguments


class StatusArguments(ToolArguments):
    """The arguments of status: whether to list the whole Backlog."""

    backlog: bool = Field(
        default=False,
        description="true to list every item of the Backlog, in its order, not the first few",
    )


class BriefArguments(ToolArguments):
    """The arguments of brief: the id of a work item."""

    id: str = Field(description="the id of the work item, in any state, as S-0001")
    not_named: bool = Field(
        default=False,
        description="true to list the files changed in the worktree that the started Task "
        "does not name, as a JSON list, instead of the whole brief",
    )


class ShowArguments(ToolArguments):
    """The arguments of show: the id of a work item or of a Feature, the name of a term or the ref
    of a knowledge line."""

    id: str = Field(
        description="the id of a work item or of a Feature, as S-0001 or F-0001, "
        "the name of a term or the ref of a knowledge line, as S-0001#2"
    )


class AboutArguments(ToolArguments):
    """The arguments of about: the id of a work item or of a Feature, a term or a file."""

    id: str | list[str] = Field(
        description="the id of a work item or of a Feature, the name of a term, "
        "or the path of a file from the directory; a list of ids, with through true, gives the "
        "lines of every path and term at once"
    )
    through: bool = Field(
        default=False,
        description="true to leave out the history of a file: its governing lines and terms, "
        "with no touched_by",
    )


class KnowledgeArguments(ToolArguments):
    """The arguments of knowledge: the options of fgraph knowledge, each one optional."""

    kind: Literal["finding", "decision", "deviation"] | None = Field(
        default=None, description="the lines of one kind alone"
    )
    about: str | None = Field(default=None, description="the lines about one term alone")
    search: str | None = Field(
        default=None, description="the lines whose text holds this text, in any case"
    )
    live: bool = Field(
        default=False, description="true for the live lines alone: those no later line supersedes"
    )
    unreached: bool = Field(
        default=False,
        description="true for the live standing lines of finished items that govern no file "
        "and are about no term",
    )
    mark: Literal["standing", "open"] | None = Field(
        default=None, description="the lines of one mark alone: standing or open"
    )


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


STATUS = Tool(
    "status",
    "List the items of the record by bucket, as fgraph status --format json --short prints them: "
    "each bucket with its count and the first items the configuration lists, no Tasks; with "
    "backlog true, every item of the Backlog, as fgraph status --backlog --format json --short "
    "prints them; read a work item whole with the tool show; run in the worktree of a work item, "
    "the record of main",
    StatusArguments,
    _status,
)

BRIEF = Tool(
    "brief",
    "Print the brief of a work item, as fgraph brief ID --format json prints it; with not_named "
    "true, the files changed in its worktree that its started Task does not name, as "
    "fgraph brief ID --format json --not-named prints them",
    BriefArguments,
    _brief,
)

SHOW = Tool(
    "show",
    "Print a work item, a Feature, a term or one knowledge line by its ref, as fgraph show ID "
    "--format json prints it",
    ShowArguments,
    _show,
)

KNOWLEDGE = Tool(
    "knowledge",
    "List the knowledge lines of the record, as fgraph knowledge --format json prints them; "
    "kind, about, search, live, unreached and mark are the options of the command of that name, "
    "each one narrowing the list: live and mark standing give the live standing lines alone",
    KnowledgeArguments,
    _knowledge,
)

ABOUT = Tool(
    "about",
    "List the links of a work item, a Feature, a term or a file, "
    "as fgraph about ID --format json prints them; with through true, the governing lines and "
    "terms of a file with no touched_by, as fgraph about ID --format json --through prints them; "
    "id may be a list of ids, as fgraph about ID... --format json --through prints the "
    "lines of several paths and terms",
    AboutArguments,
    _about,
)

CONTEXT = Tool(
    "context",
    "Print the context of the record for the start of a session, as fgraph context prints it: "
    "the status, the term names, the standing lines and the open questions of the record, under "
    "10000 characters; the rest is read with the tools knowledge and terms",
    ToolArguments,
    _context,
)

READ_TOOLS = (STATUS, BRIEF, SHOW, KNOWLEDGE, ABOUT, CONTEXT)
