"""The parser of shortfall: the read of what a record falls short of, which takes no argument."""

import argparse

from flowgraph.parser.base import Commands, new_command
from flowgraph.shortfall.document import ShortfallFormat


def shortfall_command(commands: Commands) -> argparse.ArgumentParser:
    """The parser of shortfall, which lists what the record falls short of, by kind."""
    shortfall = new_command(
        commands,
        "shortfall",
        "list where the record falls short of its vocabulary, by kind: the items about no term, "
        "by bucket",
    )
    shortfall.add_argument(
        "--format",
        default=ShortfallFormat.TEXT,
        metavar="FORMAT",
        help=(
            f"the format it prints: {ShortfallFormat.TEXT}, the default, or {ShortfallFormat.JSON}"
        ),
    )
    return shortfall
