"""The options of the decision that complete, land and remove share, added to their parsers."""

import argparse


def add_decision(command: argparse.ArgumentParser, spike: bool = True) -> None:
    """Add the options of the decision of a Spike, or of the line a removal keeps."""
    add = command.add_argument
    if spike:
        add("--decision", metavar="TEXT", help="what answers its hypothesis or options, of a Spike")
        add("--answer", metavar="WORD", help="the yes or no of a hypothesis, or one of its options")
    add("--about", action="append", metavar="TERM", help="a term the decision is about")
    add("--governs", action="append", metavar="PATH", help="a file the decision governs")
