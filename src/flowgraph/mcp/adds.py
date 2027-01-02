"""The adds of fgraph mcp: the tools a coordinator files a plan by.

One tool per kind, since each kind takes its own arguments and the input schema of a tool is one
object; each is fgraph add of that kind run in the directory the call names and written where
fgraph writes it -- a work item, a Feature and a term on main, a Task of a started work item in its
worktree. The arguments are those of the command, directory included. No argument confirms a plan:
the developer agrees it before the first add, outside fgraph. Every option is given as
--option=value and the title or the name after --; a title or a name that starts with a dash is
refused by command_of, a text after an option stays text (B-0250).
"""

from typing import ClassVar

from pydantic import Field

from flowgraph.mcp.tools import Tool, ToolArguments
from flowgraph.mcp.words import ComplexityWord

# The arguments the command takes as a word and not as an option, one per kind.
WORDS = ("title", "name")
STATE = "the initial state"


class _Item(ToolArguments):
    """What every add takes: the title, and the free text."""

    words: ClassVar[dict[str, str]] = {"title": "title"}

    title: str = Field(description="what is true once done")


class _Piece(_Item):
    """What a work item takes beside its parts: the free text and its relations."""

    description: str | None = None
    parent: str | None = Field(default=None, description="the Feature it is under")
    realizes: str | None = Field(default=None, description="its Feature criterion, from 1")
    complexity: ComplexityWord | None = Field(default=None, description="low, medium or high")
    depends_on: list[str] = Field(default_factory=list)
    filed_during: str | None = None
    amends: str | None = Field(default=None, description="the completed work item it changes")
    about: list[str] = Field(default_factory=list, description="a term it is about")
    external_name: str | None = Field(
        default=None, description="a counterpart the tracker holds, as AB#123"
    )


class _Scenario(_Piece):
    """A Story or an Upkeep: its Given and When, then its Then as one state, invariants or cases."""

    given: str = Field(description=STATE)
    when: str = Field(description="the action")
    then: str | None = Field(default=None, description="the expected state")
    invariant: list[str] = Field(default_factory=list, description="an invariant, in place of then")
    case: list[str] = Field(default_factory=list, description="INPUT=>OUTPUT, in place of then")


class StoryArguments(_Scenario):
    """The arguments of add_story."""


class UpkeepArguments(_Scenario):
    """The arguments of add_upkeep."""


class BugArguments(_Piece):
    """The arguments of add_bug: observed and expected, its steps and what it was seen on."""

    observed: str = Field(description="what happens")
    expected: str = Field(description="what we wish to see")
    steps: str | None = Field(
        default=None,
        description="the commands that reproduce it from an empty repository, or test",
    )
    test: str | None = Field(
        default=None, description="the failing test as PATH::NAME, in place of steps"
    )
    seen_on: str = Field(description="a version or a commit sha it was seen on")


class SpikeArguments(_Piece):
    """The arguments of add_spike: its hypothesis, or its options and measures.

    The two lists carry no description: the tools array holds a ceiling of its size.
    """

    hypothesis: str | None = Field(
        default=None, description="a yes/no question, one of the two forms of a Spike"
    )
    option: list[str] = Field(default_factory=list)
    measure: list[str] = Field(default_factory=list)


class RiskArguments(_Item):
    """The arguments of add_risk: the event, what is observed, what it costs, its response."""

    title: str = Field(description="the event that may happen")
    trigger: str = Field(description="what is observed when it happens")
    impact: str = Field(description="what it costs once it happens")
    response: str | None = Field(default=None, description="what is planned for it while open")
    parent: str | None = Field(default=None, description="the Feature it is under")
    complexity: ComplexityWord | None = Field(default=None, description="low, medium or high")
    depends_on: list[str] = Field(default_factory=list)
    filed_during: str | None = None
    about: list[str] = Field(default_factory=list, description="a term it is about")
    description: str | None = None


class FeatureArguments(_Item):
    """The arguments of add_feature: its criteria, each what the user experiences."""

    criterion: list[str] = Field(
        min_length=1, description="what the user experiences, one per criterion"
    )
    description: str | None = None
    about: list[str] = Field(default_factory=list, description="a term it is about")
    external_name: str | None = Field(
        default=None, description="a counterpart the tracker holds, as AB#123"
    )


class TaskArguments(_Item):
    """The arguments of add_task: the work item it is written for and its expected output."""

    title: str = Field(
        description="an action verb and its work object, with no arrow or target state"
    )
    parent: str = Field(description="the work item it is written for")
    output: str
    check: str | None = Field(
        default=None,
        description="the command that checks it; needed with the development on, not for a Spike's",
    )
    description: str | None = None
    guard: bool = Field(
        default=False, description="its check passes on its first run; complete asks no red"
    )


class TermArguments(ToolArguments):
    """The arguments of add_term: its name and what it means."""

    words: ClassVar[dict[str, str]] = {"name": "name"}

    name: str = Field(description="lowercase words joined by -")
    means: str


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


def _risk(given: RiskArguments) -> list[str]:
    return _add("risk", given)


def _task(given: TaskArguments) -> list[str]:
    return _add("task", given)


def _term(given: TermArguments) -> list[str]:
    return _add("term", given)


ADD_TOOLS = (
    Tool(
        "add_feature",
        "Add a Feature with its criteria, on main",
        FeatureArguments,
        _feature,
    ),
    Tool("add_story", "Add a Story with its Given / When / Then, on main", StoryArguments, _story),
    Tool(
        "add_upkeep",
        "Add an Upkeep with its Given / When / Then, on main",
        UpkeepArguments,
        _upkeep,
    ),
    Tool("add_bug", "Add a Bug with its observed and expected, on main", BugArguments, _bug),
    Tool(
        "add_spike",
        "Add a Spike with its hypothesis answered yes or no, "
        "or its options compared on measures, on main",
        SpikeArguments,
        _spike,
    ),
    Tool("add_risk", "Add a Risk with its trigger and impact, on main", RiskArguments, _risk),
    Tool(
        "add_task",
        "Add a Task with its expected output, in the worktree of a started work item, else on main",
        TaskArguments,
        _task,
    ),
    Tool("add_term", "Add a term with its meaning, on main", TermArguments, _term),
)
