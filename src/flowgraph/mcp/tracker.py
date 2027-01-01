"""The tools of fgraph mcp on the tracker: the reads, and the push and the pull that write."""

from enum import StrEnum
from typing import ClassVar

from pydantic import Field

from flowgraph.mcp.tools import Tool, ToolArguments, ToolArgumentsError

NO_IDS = "refused: an answer needs the id of an item; an answer for every item is the developer's"


class PullAnswer(StrEnum):
    """How an asked drift is answered: keep the record, or take the text of the tracker."""

    KEEP = "keep"
    TAKE = "take"


class PullArguments(ToolArguments):
    """The arguments of tracker_pull: the ids to answer and the answer, each one optional."""

    words: ClassVar[dict[str, str]] = {"ids": "id"}

    ids: list[str] = Field(default_factory=list, description="items to answer")
    answer: PullAnswer | None = Field(
        default=None, description="keep puts the counterpart back, take takes its text"
    )


def _plan(_: ToolArguments) -> list[str]:
    return ["tracker", "plan"]


def _drift(_: ToolArguments) -> list[str]:
    return ["tracker", "drift"]


def _pull(given: PullArguments) -> list[str]:
    if given.answer is not None and not given.ids:
        raise ToolArgumentsError(NO_IDS)
    answer = [] if given.answer is None else [f"--{given.answer}"]
    return ["tracker", "pull", *answer, *given.ids]


TRACKER_PLAN = Tool(
    "tracker_plan",
    "Print what the counterpart of each Feature and work item would take; no tracker call, "
    "writes nothing",
    ToolArguments,
    _plan,
)

TRACKER_DRIFT = Tool(
    "tracker_drift",
    "Print each change made in the tracker since the last push; reads it, writes nothing",
    ToolArguments,
    _drift,
)

TRACKER_READS = (TRACKER_PLAN, TRACKER_DRIFT)


def _push(_: ToolArguments) -> list[str]:
    return ["tracker", "push", "--by-session"]


TRACKER_PUSH = Tool(
    "tracker_push",
    "Create the counterparts of the record in its tracker, refused under tracker.approver = "
    "developer; writes the tracker and the record",
    ToolArguments,
    _push,
)

TRACKER_PULL = Tool(
    "tracker_pull",
    "List the drifts asked, and answer those of the ids given by keep or take; writes the "
    "tracker or the record by tracker.resolution-text",
    PullArguments,
    _pull,
)
