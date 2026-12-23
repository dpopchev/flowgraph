"""The options of the decision that complete, land and remove share, added to their parsers."""

import argparse

from flowgraph.criterion import ANSWERS_LISTED


def add_decision(command: argparse.ArgumentParser, spike: bool = True, risk: bool = False) -> None:
    """Add the options of the decision of a Spike, or of the line a removal keeps.

    The help of --answer names the four answers of a Risk too when risk is given.
    """
    add = command.add_argument
    if spike:
        add("--decision", metavar="TEXT", help="what answers its hypothesis or options, of a Spike")
        answer = "the yes or no of a hypothesis, or one of its options"
        if risk:
            answer += f"; a Risk takes {ANSWERS_LISTED}"
        add("--answer", metavar="WORD", help=answer)
    add("--about", action="append", metavar="TERM", help="a term the decision is about")
    add("--governs", action="append", metavar="PATH", help="a file the decision governs")
