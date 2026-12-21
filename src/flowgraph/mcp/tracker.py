"""The reads of fgraph mcp on the tracker: the tools that print what the commands print."""

from flowgraph.mcp.tools import Tool, ToolArguments


def _plan(_: ToolArguments) -> list[str]:
    return ["tracker", "plan"]


def _drift(_: ToolArguments) -> list[str]:
    return ["tracker", "drift"]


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
