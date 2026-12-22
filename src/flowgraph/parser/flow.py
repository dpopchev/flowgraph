"""The parser of flow: the weeks and the completed work items it counts, and its format."""

import argparse

from flowgraph.output_format import OutputFormat
from flowgraph.parser.base import Commands, new_command


def flow_command(commands: Commands) -> argparse.ArgumentParser:
    """The parser of flow, which prints the flow of the whole record."""
    flow = new_command(
        commands,
        "flow",
        "print the work items completed, the terms added and the knowledge lines noted and "
        "superseded per week, and the cycle time of the last completed ones",
    )
    flow.add_argument(
        "--weeks",
        type=int,
        default=4,
        metavar="N",
        help="the weeks it counts, this week first: 4 by default, at least 1",
    )
    flow.add_argument(
        "--last",
        type=int,
        default=10,
        metavar="N",
        help="the last completed work items whose cycle time it takes: 10 by default, at least 1",
    )
    flow.add_argument(
        "--about",
        metavar="TERM",
        help="print the movement of this term instead: the work items completed about it and "
        "the commits that changed its files per week, its open Bugs and the work that can "
        "start; --last is not used",
    )
    flow.add_argument(
        "--format",
        default=OutputFormat.TEXT,
        metavar="FORMAT",
        help=f"the format it prints: {OutputFormat.TEXT}, the default, or {OutputFormat.JSON}",
    )
    return flow
