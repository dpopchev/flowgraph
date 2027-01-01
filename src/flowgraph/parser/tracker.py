"""The parser of tracker: the actions that plan the record, push it, tell its drift and pull it."""

import argparse

from flowgraph.parser.base import Commands, new_command
from flowgraph.record.config_file import Resolution


def tracker_command(
    commands: Commands,
) -> tuple[argparse.ArgumentParser, dict[str, argparse.ArgumentParser]]:
    """The parser of tracker, and of each action it takes under its name."""
    tracker = new_command(
        commands, "tracker", "plan, push and pull the counterparts of the record in its tracker"
    )
    actions = tracker.add_subparsers(dest="action", metavar="ACTION", required=True)
    plan = new_command(
        actions,
        "plan",
        "print one line per Feature and work item: its id, then the type, state, tags, area and "
        "iteration its counterpart would take, with no call to the tracker",
    )
    push = new_command(
        actions,
        "push",
        "create the counterpart of each Feature and work item in the tracker, the Features "
        "first, and bring each counterpart in step with its item; print one line per "
        "counterpart created: its id, then its external name",
    )
    # The tool tracker_push gives it, so that the command refuses a session under developer.
    push.add_argument("--by-session", action="store_true", help=argparse.SUPPRESS)
    drift = new_command(
        actions,
        "drift",
        "print one line per change made in the tracker since the last push: the item, its "
        "external name, the field, its value in the record and in the tracker, who changed it "
        "and when, each counterpart of an item in Backlog or started that the area no longer "
        "returns as gone, and each counterpart no item names as new; nothing is written",
    )
    pull = new_command(
        actions,
        "pull",
        "resolve each title and description edited in the tracker since the last push by "
        "tracker.resolution-text: under tracker the item takes them, under record the "
        "counterpart is put back, under ask the drift is listed and nothing is written; under "
        "tracker remove each item whose counterpart was moved to the removed state, naming who "
        "moved it and when, and under ask list that move, as any other state, as asked; "
        "block each started work item whose counterpart was tagged blocked, naming who tagged "
        "it and when, and unblock it once the tag is "
        "taken off; list each item tagged tracker.tag-new that no item names, with its "
        "fgraph add line, nothing written; print one line per item taken, put back, removed, "
        "blocked or unblocked, then each drift asked as a block of its record and tracker "
        "values with the commands --keep and --take under each item, then each counterpart "
        "gone, then each new item; an asked drift is answered by --keep or --take",
        "The lines of a pull come in this order: one line per item taken, put back, removed, "
        "blocked or unblocked; then each drift asked as a block of its record and tracker values, "
        "with the commands --keep and --take under each item; then each counterpart gone; then "
        "each new item, with its fgraph add line; then each outside item in progress, its "
        "external name, its type, its state and its title, tab-separated, for which nothing is "
        "written. An asked drift is answered by --keep or --take, or by --resolution.",
    )
    pull.add_argument(
        "ids",
        nargs="*",
        metavar="ID",
        help="answer the drift of the Feature or work item of that id alone, once per id; the "
        "drift of every other is listed as asked; every item when none is given",
    )
    answer = pull.add_mutually_exclusive_group()
    answer.add_argument(
        "--resolution",
        choices=(Resolution.RECORD.value, Resolution.TRACKER.value),
        metavar="record|tracker",
        help="the answer of this run in place of tracker.resolution-text: record puts the "
        "counterpart back, tracker takes its text",
    )
    answer.add_argument(
        "--keep",
        dest="resolution",
        action="store_const",
        const=Resolution.RECORD.value,
        help="answer as --resolution record: put the counterpart back",
    )
    answer.add_argument(
        "--take",
        dest="resolution",
        action="store_const",
        const=Resolution.TRACKER.value,
        help="answer as --resolution tracker: take the text of the counterpart",
    )
    return tracker, {"plan": plan, "push": push, "drift": drift, "pull": pull}
