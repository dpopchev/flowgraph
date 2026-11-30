"""The parser of context: the budget of characters the status and the open questions fit."""

import argparse

from flowgraph.parser.base import Commands, new_command

# The characters a context is cut to when --budget is not given.
BUDGET = "10000"


def context_command(commands: Commands) -> argparse.ArgumentParser:
    """The parser of context, which prints the status and the open questions of the record."""
    context = new_command(
        commands,
        "context",
        "print the status and the open questions of the record under a budget of characters, "
        "for the start of a session",
    )
    context.add_argument(
        "--budget",
        default=BUDGET,
        metavar="N",
        help=f"the characters it prints at most, a whole number of 1 or more; {BUDGET} by default",
    )
    return context
