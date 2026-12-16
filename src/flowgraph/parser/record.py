"""The parser of record: the action that carries the commits of the record to the remote main."""

import argparse

from flowgraph.parser.base import Commands, new_command


def record_command(
    commands: Commands,
) -> tuple[argparse.ArgumentParser, dict[str, argparse.ArgumentParser]]:
    """The parser of record, and of each action it takes under its name."""
    record = new_command(
        commands, "record", "carry the commits of the record to a main that takes pull requests"
    )
    actions = record.add_subparsers(dest="action", metavar="ACTION", required=True)
    push = new_command(
        actions,
        "push",
        "carry the commits of main its remote lacks, the record's alone, by one record-pull-"
        "request: main is pushed to the branch fgraph/record of its remote, the pull request "
        "to main opened, approved and completed with a merge commit, and main caught up; under "
        'delivery.main = "pull-request" with a tracker set; print one line',
    )
    return record, {"push": push}
