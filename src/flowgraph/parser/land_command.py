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
    'with "landed ID at SHA". A run again while its pull request is open, under '
    'development.approver = developer, prints "its pull request URL is open: ID waits for its '
    'merge" and opens none.'
)

# What a landing prints after its merge, which the help of land prints after the paragraph above.
LANDING = (
    'A landing prints "landed ID at SHA", then "run: WHEN -> THEN" for the criterion to run on '
    "main at that commit: one line per invariant, a case reading "
    '"run: WHEN with INPUT -> OUTPUT", the expected of a Bug, nothing for a Spike. Then, for each '
    'standing decision that governs a file the landing changed, "governed: REF governs PATHS, keep '
    'it or replace it: FIRST SENTENCE", one line a decision, PATHS the paths it governs that the '
    'landing changed, the first five and "and N more". Then it starts '
    "the next work item of the Feature the landed one is under, or prints "
    '"not started: WHY" when that one cannot start. Then it prints what the delivery did: '
    '"pushed main to REMOTE" under delivery.push, or under delivery.main = pull-request "carried N '
    'commits of the record to main by its record-pull-request URL at SHA" in its place, '
    '"tagged TAG at SHA" under delivery.tag, '
    '"installed: CMD passed" under delivery.install, and no installed line under '
    "delivery.install_at = release, but for a landing that tags, which installs once its tag is "
    "made."
)


def land_command(commands: Commands) -> argparse.ArgumentParser:
    """The parser of land, under the commands; its decision options are those of complete."""
    land = new_command(
        commands,
        "land",
        "land a started work item on main: merge its branch, run its gate and complete it",
    )
    land.description = f"{PULL_REQUEST}\n\n{LANDING}"
    land.add_argument("id", metavar="ID", help="the id of the work item")
    land.add_argument(
        "--message",
        metavar="TEXT",
        help="the message of the commit the landing makes: needed by merge-commit and by squash",
    )
    land.add_argument(
        "--approved",
        action="store_true",
        help="the developer approved the landing, given on the command line alone or by the merge "
        "of a pull request: needed under development.approver = developer",
    )
    add_decision(land)
    return land
