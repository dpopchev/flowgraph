"""The record tools of fgraph mcp: the record as a whole, beside the tools of one work item.

Each is the command it names run in the directory the call names: main for a release and for a set
of the configuration. goal and config show write nothing (READS of src/flowgraph/parser/locked.py).
The three actions of fgraph config a session needs are three tools, config_show, config_set and
config_unset, since the name of a tool is one word. No tool takes an approval: a release on the word
of the developer is a rule of the session. config_set and config_unset refuse the keys of HeldKey,
which the developer sets with fgraph config set and clears with fgraph config unset.
"""

from enum import StrEnum
from typing import ClassVar

from pydantic import Field

from flowgraph.mcp.tools import Tool, ToolArguments, ToolArgumentsError
from flowgraph.record.config import (
    DELIVERY_APPROVER,
    DELIVERY_BUMP,
    DELIVERY_INSTALL,
    DELIVERY_INSTALL_AT,
    DELIVERY_MAIN,
    DELIVERY_PUSH,
    DELIVERY_TAG,
    DEVELOPMENT_APPROVER,
    DEVELOPMENT_ENABLED,
    DEVELOPMENT_GATE,
    DEVELOPMENT_LINT,
    DEVELOPMENT_MERGE,
    DEVELOPMENT_MODE,
    GIT_COMMIT,
)
from flowgraph.record.config_key import (
    ABOUT_EXCLUDE,
    TRACKER_APPROVER,
    TRACKER_AREA,
    TRACKER_ITERATION,
    TRACKER_NAME,
    TRACKER_ORGANIZATION,
    TRACKER_PROJECT,
    TRACKER_RESOLUTION_TEXT,
    TRACKER_TEAM,
    TRACKER_TOKEN_FILE,
)


class HeldKey(StrEnum):
    """The keys of the configuration that hold a word of the developer, which no tool sets.

    They decide what reaches main, what leaves the machine, which commands run through the shell,
    which file the token of the tracker is read from, how an edited text is resolved, who
    approves a release and who pushes to the tracker. The keys that name the tracker are held so
    that no session aims a read of the tracker, or an answer of a drift, at another organization
    or project the token reaches.
    """

    APPROVER = DEVELOPMENT_APPROVER
    GATE = DEVELOPMENT_GATE
    PUSH = DELIVERY_PUSH
    BUMP = DELIVERY_BUMP
    INSTALL = DELIVERY_INSTALL
    LINT = DEVELOPMENT_LINT
    TOKEN_FILE = TRACKER_TOKEN_FILE
    RESOLUTION_TEXT = TRACKER_RESOLUTION_TEXT
    NAME = TRACKER_NAME
    ORGANIZATION = TRACKER_ORGANIZATION
    PROJECT = TRACKER_PROJECT
    AREA = TRACKER_AREA
    TEAM = TRACKER_TEAM
    ITERATION = TRACKER_ITERATION
    ENABLED = DEVELOPMENT_ENABLED
    MERGE = DEVELOPMENT_MERGE
    TAG = DELIVERY_TAG
    INSTALL_AT = DELIVERY_INSTALL_AT
    MODE = DEVELOPMENT_MODE
    COMMIT = GIT_COMMIT
    EXCLUDE = ABOUT_EXCLUDE
    MAIN = DELIVERY_MAIN
    RELEASE_APPROVER = DELIVERY_APPROVER
    PUSH_APPROVER = TRACKER_APPROVER


HELD = "refused: {key} is the developer's to set; run `fgraph config set {key} VALUE` yourself"
HELD_UNSET = "refused: {key} is the developer's to clear; run `fgraph config unset {key}` yourself"


class ReleaseArguments(ToolArguments):
    """The arguments of release: the version to tag, or the flag that tags the next one."""

    version: str | None = Field(
        default=None,
        description="the version to tag, as v1.0.0",
    )
    yes: bool = Field(default=False, description="tag the computed version")
    patch: bool = Field(default=False, description="tag the next patch")
    minor: bool = Field(default=False, description="tag the next minor")


class GoalArguments(ToolArguments):
    """The arguments of goal: the Features and the hours their one /goal line is bound to."""

    words: ClassVar[dict[str, str]] = {"id": "id"}

    id: list[str] = Field(min_length=1, description="the ids of the Features")
    hours: str | None = Field(
        default=None, description="the hours, a whole number of 1 or more; 8 by default"
    )


class ConfigSetArguments(ToolArguments):
    """The arguments of config_set: the key of the configuration and the value it takes."""

    words: ClassVar[dict[str, str]] = {"key": "key", "value": "value"}

    key: str = Field(description="a key config_show lists")
    value: str = Field(description="the value")


class ConfigUnsetArguments(ToolArguments):
    """The arguments of config_unset: the key of the configuration taken back to its default."""

    words: ClassVar[dict[str, str]] = {"key": "key"}

    key: str = Field(description="a key config_show lists")


def _release(given: ReleaseArguments) -> list[str]:
    flags = [f"--{flag}" for flag in ("yes", "patch", "minor") if getattr(given, flag)]
    return [
        "release",
        *([f"--version={given.version}"] if given.version is not None else []),
        *flags,
    ]


def _goal(given: GoalArguments) -> list[str]:
    return ["goal", *given.id, *([f"--hours={given.hours}"] if given.hours is not None else [])]


def _config_show(_: ToolArguments) -> list[str]:
    return ["config", "show"]


def _config_set(given: ConfigSetArguments) -> list[str]:
    if any(given.key == key for key in HeldKey):
        raise ToolArgumentsError(HELD.format(key=given.key))
    return ["config", "set", "--", given.key, given.value]


def _config_unset(given: ConfigUnsetArguments) -> list[str]:
    if any(given.key == key for key in HeldKey):
        raise ToolArgumentsError(HELD_UNSET.format(key=given.key))
    return ["config", "unset", "--", given.key]


RECORD_TOOLS = (
    Tool(
        "release",
        "Print the next version of main with why; tag it with yes, patch, minor or version",
        ReleaseArguments,
        _release,
    ),
    Tool(
        "goal",
        "Print the one /goal line of the Features, bound to the hours given",
        GoalArguments,
        _goal,
    ),
    Tool(
        "config_show",
        "List every key of the configuration with its value",
        ToolArguments,
        _config_show,
    ),
    Tool(
        "config_set",
        "Set one key of the configuration; it refuses the keys the developer sets",
        ConfigSetArguments,
        _config_set,
    ),
    Tool(
        "config_unset",
        "Clear one key of the configuration; it refuses the keys the developer clears",
        ConfigUnsetArguments,
        _config_unset,
    ),
)
