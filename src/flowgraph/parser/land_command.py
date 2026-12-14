"""The parser of land: the landing of a started work item on main, with the decision it may take."""

import argparse

from flowgraph.parser.base import Commands, new_command
from flowgraph.parser.decision_options import add_decision


def land_command(commands: Commands) -> argparse.ArgumentParser:
    """The parser of land, under the commands; its decision options are those of complete."""
    land = new_command(
        commands,
        "land",
        "land a started work item on main: merge its branch, run its gate and complete it",
    )
    land.add_argument("id", metavar="ID", help="the id of the work item")
    land.add_argument(
        "--message",
        metavar="TEXT",
        help="the message of the commit the landing makes: needed by merge-commit and by squash",
    )
    land.add_argument(
        "--approved",
        action="store_true",
        help="the developer approved the landing: needed under development.approver = developer",
    )
    add_decision(land)
    return land
