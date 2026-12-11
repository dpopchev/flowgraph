"""The parser of tracker: the actions that read the record against its tracker."""

import argparse

from flowgraph.parser.base import Commands, new_command


def tracker_command(
    commands: Commands,
) -> tuple[argparse.ArgumentParser, dict[str, argparse.ArgumentParser]]:
    """The parser of tracker, and of each action it takes under its name."""
    tracker = new_command(commands, "tracker", "plan the counterparts of the record in its tracker")
    actions = tracker.add_subparsers(dest="action", metavar="ACTION", required=True)
    plan = new_command(
        actions,
        "plan",
        "print one line per Feature and work item: its id, then the type, state, tags, area and "
        "iteration its counterpart would take, with no call to the tracker",
    )
    return tracker, {"plan": plan}
