"""The parser of scope: the path whose place in the brief of the started Task is answered."""

import argparse

from flowgraph.parser.base import Commands, new_command


def scope_command(commands: Commands) -> argparse.ArgumentParser:
    """The parser of scope, which answers by its exit status whether the brief names a path."""
    scope = new_command(
        commands,
        "scope",
        "answer by the exit status whether the brief of the started Task names a path: 0 in, 1 out",
    )
    scope.add_argument(
        "path", metavar="PATH", help="the path of the file, absolute or from this directory"
    )
    return scope
