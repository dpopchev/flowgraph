"""The parser of shortfall: the read of what a record falls short of, which takes no argument."""

import argparse

from flowgraph.parser.base import Commands, WholeWordsFormatter, new_command
from flowgraph.shortfall.document import ShortfallFormat


def shortfall_command(commands: Commands) -> argparse.ArgumentParser:
    """The parser of shortfall, which lists what the record falls short of, by kind."""
    shortfall = new_command(
        commands,
        "shortfall",
        "list where the record falls short of its vocabulary, by kind: item-about-no-term, "
        "term-nothing-is-about, standing-line-no-file-no-term, standing-line-path-gone, "
        "doc-no-standing-line, term-no-module, package-no-term",
    )
    shortfall.description = (
        "List where the record falls short of its vocabulary, by kind: item-about-no-term, "
        "term-nothing-is-about, standing-line-no-file-no-term, standing-line-path-gone, "
        "doc-no-standing-line, term-no-module or package-no-term."
    )
    shortfall.formatter_class = WholeWordsFormatter
    shortfall.add_argument(
        "--format",
        default=ShortfallFormat.TEXT,
        metavar="FORMAT",
        help=(
            f"the format it prints: {ShortfallFormat.TEXT}, the default, or {ShortfallFormat.JSON}"
        ),
    )
    return shortfall
