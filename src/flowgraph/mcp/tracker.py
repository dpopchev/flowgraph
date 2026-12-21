"""The tools of fgraph mcp on the tracker: the reads, and the pull that writes."""

from typing import Literal

from pydantic import Field

from flowgraph.mcp.tools import Tool, ToolArguments, ToolArgumentsError

NO_IDS = "refused: an answer needs the id of an item; an answer for every item is the developer's"


class PullArguments(ToolArguments):
    """The arguments of tracker_pull: the ids to answer and the answer, each one optional."""

    ids: list[str] = Field(default_factory=list, description="items to answer")
    answer: Literal["keep", "take"] | None = Field(
        default=None, description="keep puts the counterpart back, take takes its text"
    )


def _plan(_: ToolArguments) -> list[str]:
    return ["tracker", "plan"]


def _drift(_: ToolArguments) -> list[str]:
    return ["tracker", "drift"]


def _pull(given: PullArguments) -> list[str]:
    for each in given.ids:
        if each.startswith("-"):
            raise ToolArgumentsError(
                f"refused: {each} is no id of an item: an id does not begin with a dash"
            )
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

TRACKER_PULL = Tool(
    "tracker_pull",
    "List the drifts asked, and answer those of the ids given by keep or take; writes the "
    "tracker or the record by tracker.resolution-text",
    PullArguments,
    _pull,
)
