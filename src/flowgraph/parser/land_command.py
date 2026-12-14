"""The parser of land: the landing of a started work item on main, with the decision it may take."""

import argparse

from flowgraph.parser.base import Commands, new_command
from flowgraph.parser.decision_options import add_decision

# What a landing through a pull request does, which the help of land prints under its usage.
PULL_REQUEST = (
    "With development.merge = pull-request and tracker.name set, no --approved is needed: under "
    "development.approver = developer the merge of the pull request in the tracker is the "
    "approval, under agent the landing approves and completes it. Under development.approver = "
    'developer the first run prints "pushed BRANCH to REMOTE", "opened its pull request: URL" '
    'and "ID is not completed: it waits for the merge of its pull request -- run fgraph land ID '
    'again once it is merged", and exits 0; the run once it is merged completes the work item, '
    'with "landed ID at SHA".'
)


def land_command(commands: Commands) -> argparse.ArgumentParser:
    """The parser of land, under the commands; its decision options are those of complete."""
    land = new_command(
        commands,
        "land",
        "land a started work item on main: merge its branch, run its gate and complete it",
    )
    land.description = PULL_REQUEST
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
