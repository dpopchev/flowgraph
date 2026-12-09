"""The record tools of fgraph mcp: the record as a whole, beside the tools of one work item.

Each is the command it names run in the directory the call names: main for a release and for a set
of the configuration. goal and config show write nothing (READS of src/flowgraph/parser/locked.py).
The two actions of fgraph config a session needs are two tools, config_show and config_set, since
the name of a tool is one word; fgraph config unset is not served (the criterion of S-0186 names
four). No tool takes an approval: a release on the word of the developer is a rule of the session.
config_set refuses the keys of HeldKey, which the developer sets with fgraph config set.
"""

from enum import StrEnum

from pydantic import Field

from flowgraph.mcp.tools import Tool, ToolArguments, ToolArgumentsError
from flowgraph.record.config import (
    DELIVERY_BUMP,
    DELIVERY_INSTALL,
    DELIVERY_PUSH,
    DEVELOPMENT_APPROVER,
    DEVELOPMENT_GATE,
    DEVELOPMENT_LINT,
)


class HeldKey(StrEnum):
    """The keys of the configuration that hold a word of the developer, which no tool sets.

    The first two decide what reaches main, the third what leaves the machine, the fourth and the
    fifth a command a delivery runs through the shell, the sixth a command a completion runs; a
    seventh key is one more member.
    """

    APPROVER = DEVELOPMENT_APPROVER
    GATE = DEVELOPMENT_GATE
    PUSH = DELIVERY_PUSH
    BUMP = DELIVERY_BUMP
    INSTALL = DELIVERY_INSTALL
    LINT = DEVELOPMENT_LINT


HELD = "refused: {key} is the developer's to set; run `fgraph config set {key} VALUE` yourself"


class ReleaseArguments(ToolArguments):
    """The arguments of release: the version to tag, when it is not the next one."""

    version: str | None = Field(
        default=None,
        description="the version to tag, as v1.0.0, instead of the next one the completed work "
        "names",
    )


class GoalArguments(ToolArguments):
    """The arguments of goal: the Features and the hours their one /goal line is bound to."""

    id: list[str] = Field(
        min_length=1, description="the ids of the Features, one or more, each named once"
    )
    hours: str | None = Field(
        default=None,
        description="the hours the goal is bound to, a whole number of 1 or more; 8 by default",
    )


class ConfigSetArguments(ToolArguments):
    """The arguments of config_set: the key of the configuration and the value it takes."""

    key: str = Field(description="a key config_show lists, as development.enabled")
    value: str = Field(description="the value the key takes, as a text")


def _release(given: ReleaseArguments) -> list[str]:
    return ["release", *([f"--version={given.version}"] if given.version is not None else [])]


def _goal(given: GoalArguments) -> list[str]:
    return ["goal", *given.id, *([f"--hours={given.hours}"] if given.hours is not None else [])]


def _config_show(_: ToolArguments) -> list[str]:
    return ["config", "show"]


def _config_set(given: ConfigSetArguments) -> list[str]:
    if any(given.key == key for key in HeldKey):
        raise ToolArgumentsError(HELD.format(key=given.key))
    return ["config", "set", "--", given.key, given.value]


RECORD_TOOLS = (
    Tool(
        "release",
        "Tag the head of main with its next version, or the one given; it answers with the line "
        "fgraph release prints",
        ReleaseArguments,
        _release,
    ),
    Tool(
        "goal",
        "Print the one /goal line of the Features, bound to the hours given; it writes nothing",
        GoalArguments,
        _goal,
    ),
    Tool(
        "config_show",
        "List every key of the configuration with its value, as fgraph config show prints them",
        ToolArguments,
        _config_show,
    ),
    Tool(
        "config_set",
        "Set one key of the configuration, in its config.toml; it answers with the line "
        "fgraph config set prints; it refuses the keys the developer sets with fgraph config set",
        ConfigSetArguments,
        _config_set,
    ),
)
