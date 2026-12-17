"""The parser of graph: the format it prints and the side it is cut to."""

import argparse

from flowgraph.graph import JSON
from flowgraph.parser.base import Commands, new_command
from flowgraph.side import SIDES


def graph_command(commands: Commands) -> argparse.ArgumentParser:
    """The parser of graph, which prints the nodes and typed edges of the record."""
    graph = new_command(commands, "graph", "print the nodes and typed edges of the record")
    graph.add_argument(
        "--format",
        default=JSON,
        metavar="FORMAT",
        help=f"the format it prints: {JSON}, the default",
    )
    graph.add_argument(
        "--side",
        choices=SIDES,
        help="print the graph of one side alone, each link that crosses to the other side kept "
        "and its far end marked outside: project or process",
    )
    return graph
