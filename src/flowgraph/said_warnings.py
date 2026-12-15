"""The warnings a command adds to its said, on stderr after its output: those of an add, of a start
and of the Risks a listing leaves out."""

import argparse
from dataclasses import replace
from pathlib import Path

from flowgraph.development.commit import OpenGit, Said
from flowgraph.development.gate import RunGate
from flowgraph.development.task_started import passing_warning
from flowgraph.parser.add_warnings import add_warnings
from flowgraph.parser.unread import risks_left_out
from flowgraph.record import Config
from flowgraph.store.store import Store


def with_warnings(
    said: Said,
    args: argparse.Namespace,
    store: Store,
    path: Path,
    open_git: OpenGit,
    cwd: Path,
    config: Config,
    run_red: RunGate,
) -> Said:
    """The said with the warnings its command adds, and that of the Risks its output leaves out."""
    if args.command == "add":
        warned = add_warnings(args, config, said.out, path.parent)
        said = replace(said, warning=said.warning + warned)
    if args.command == "start":
        warned = passing_warning(said.out, store, path, open_git, cwd, config, run_red)
        said = replace(said, warning=said.warning + warned)
    return replace(said, warning=said.warning + risks_left_out(args, store))
