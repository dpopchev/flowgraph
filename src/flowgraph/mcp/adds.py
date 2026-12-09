"""The adds of fgraph mcp: the tools a coordinator files a plan by.

One tool per kind, since each kind takes its own arguments and the input schema of a tool is one
object; each is fgraph add of that kind run in the directory the call names and written where
fgraph writes it -- a work item, a Feature and a term on main, a Task of a started work item in its
worktree. The arguments are those of the command, directory included. No argument confirms a plan:
the developer agrees it before the first add, outside fgraph. Every option is given as
--option=value and the title or the name after --, so a text that starts with a dash is kept
(probed on 2026-11-30: fgraph add story --given=a --when=b --then=c -- -x passes the parser).
"""

from pydantic import Field

from flowgraph.mcp.tools import Tool, ToolArguments

# The arguments the command takes as a word and not as an option, one per kind.
WORDS = ("title", "name")
STATE = "the initial state"
FREE = "free text, optional"
ONCE = "; once per value"


class _Item(ToolArguments):
    """What every add takes: the title, and the free text."""

    title: str = Field(description="what is true once it is completed")


class _Piece(_Item):
    """What a work item takes beside its parts: the free text and its relations."""

    description: str | None = Field(default=None, description=FREE)
    parent: str | None = Field(
        default=None, description="the Feature it is under; it stands alone without one"
    )
    realizes: str | None = Field(
        default=None, description="the criterion of its Feature it realizes, by its place from 1"
    )
    complexity: str | None = Field(
        default=None, description="low, medium or high, read by the one who hands it to an agent"
    )
    depends_on: list[str] = Field(
        default_factory=list,
        description="a work item it waits for, which must be completed before it starts" + ONCE,
    )
    filed_during: str | None = Field(
        default=None, description="the work item it was found during; it does not change after"
    )
    amends: str | None = Field(
        default=None, description="the completed work item whose landed behavior it changes"
    )
    about: list[str] = Field(default_factory=list, description="a term it is about" + ONCE)


class _Scenario(_Piece):
    """A Story or an Upkeep: its one Given / When / Then, before its relations."""

    given: str = Field(description=STATE)
    when: str = Field(description="the action")
    then: str = Field(description="the expected state")


class StoryArguments(_Scenario):
    """The arguments of add_story."""


class UpkeepArguments(_Scenario):
    """The arguments of add_upkeep."""


class BugArguments(_Piece):
    """The arguments of add_bug: observed and expected, its steps and what it was seen on."""

    observed: str = Field(description="what happens")
    expected: str = Field(description="what we wish to see")
    steps: str = Field(description="the steps that reproduce it")
    seen_on: str = Field(description="what it was seen on, as a version")


class SpikeArguments(_Piece):
    """The arguments of add_spike: its hypothesis."""

    hypothesis: str = Field(description="a yes/no question")


class FeatureArguments(_Item):
    """The arguments of add_feature: its criteria, each what the user experiences."""

    criterion: list[str] = Field(
        min_length=1, description="what the user experiences, once per criterion; at least one"
    )
    description: str | None = Field(default=None, description=FREE)
    about: list[str] = Field(default_factory=list, description="a term it is about" + ONCE)


class TaskArguments(_Item):
    """The arguments of add_task: the work item it is written for and its expected output."""

    parent: str = Field(description="the work item it is written for")
    output: str = Field(description="the expected output")
    check: str | None = Field(
        default=None,
        description="the command that checks the Task; needed with the development on, refused off",
    )
    description: str | None = Field(default=None, description=FREE)
    guard: bool = Field(
        default=False,
        description="its check is meant to pass on its first run, "
        "so fgraph complete asks no red of it",
    )


class TermArguments(ToolArguments):
    """The arguments of add_term: its name and what it means."""

    name: str = Field(description="lowercase words joined by -; it is its id")
    means: str = Field(description="what the term means")


def _option(name: str, value: object) -> list[str]:
    """The options a field gives: none when it is unset, one per value of a list."""
    flag = "--" + name.replace("_", "-")
    if value is None or value is False:
        return []
    if value is True:
        return [flag]
    if isinstance(value, list):
        return [f"{flag}={each}" for each in value]
    return [f"{flag}={value}"]


def _add(kind: str, given: ToolArguments) -> list[str]:
    """The argv of add of the kind: each option in its field order, then -- and the title."""
    fields = [name for name in type(given).model_fields if name != "directory"]
    options = [
        option
        for name in fields
        if name not in WORDS
        for option in _option(name, getattr(given, name))
    ]
    words = [getattr(given, name) for name in fields if name in WORDS]
    return ["add", kind, *options, "--", *words]


def _story(given: StoryArguments) -> list[str]:
    return _add("story", given)


def _upkeep(given: UpkeepArguments) -> list[str]:
    return _add("upkeep", given)


def _bug(given: BugArguments) -> list[str]:
    return _add("bug", given)


def _spike(given: SpikeArguments) -> list[str]:
    return _add("spike", given)


def _feature(given: FeatureArguments) -> list[str]:
    return _add("feature", given)


def _task(given: TaskArguments) -> list[str]:
    return _add("task", given)


def _term(given: TermArguments) -> list[str]:
    return _add("term", given)


ADDS = "; it answers with the line fgraph add prints"
ON_MAIN = ", run on main"

ADD_TOOLS = (
    Tool(
        "add_feature",
        "Add a Feature, a bigger outcome that groups work items, with its criteria"
        + ON_MAIN
        + ADDS,
        FeatureArguments,
        _feature,
    ),
    Tool(
        "add_story",
        "Add a Story, new behavior with its one Given / When / Then" + ON_MAIN + ADDS,
        StoryArguments,
        _story,
    ),
    Tool(
        "add_upkeep",
        "Add an Upkeep, work that keeps a behavior, with its one Given / When / Then"
        + ON_MAIN
        + ADDS,
        UpkeepArguments,
        _upkeep,
    ),
    Tool(
        "add_bug",
        "Add a Bug, a behavior that fails, with what is observed and what is expected"
        + ON_MAIN
        + ADDS,
        BugArguments,
        _bug,
    ),
    Tool(
        "add_spike",
        "Add a Spike, a question to answer, with its hypothesis" + ON_MAIN + ADDS,
        SpikeArguments,
        _spike,
    ),
    Tool(
        "add_task",
        "Add a Task of a work item, with its expected output; run in the worktree of the work item"
        " when it is started, else on main" + ADDS,
        TaskArguments,
        _task,
    ),
    Tool(
        "add_term",
        "Add a term, a word of the project with what it means" + ON_MAIN + ADDS,
        TermArguments,
        _term,
    ),
)
