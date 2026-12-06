"""The option --board of status and of watch: the columns of the board in place of the list."""

import argparse

from flowgraph.status.board import BOARD


def add_board(status: argparse.ArgumentParser, watch: argparse.ArgumentParser) -> None:
    """Add --board to status, taken as its format, and to watch, a frame of the board."""
    status.add_argument(
        "--board",
        action="store_const",
        const=BOARD,
        dest="format",
        help="list Backlog, In Progress and Completed side by side as columns; "
        "the last of --format and --board given wins",
    )
    watch.add_argument(
        "--board",
        action="store_true",
        help="redraw the columns of the board in place of the list",
    )
