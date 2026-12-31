"""The warnings a command adds to its said, on stderr after its output: those of an add, of a
start, of a landing with no gate, of a landing that makes its tag with no install or no push, and
of a release with no install or no push."""

import argparse
from dataclasses import replace
from pathlib import Path

from flowgraph.across.delivery_moves import unchecked_warning, undelivered_warnings
from flowgraph.development.commit import OpenGit, Said
from flowgraph.development.gate import RunGate
from flowgraph.development.task_started import passing_warning
from flowgraph.parser.add_warnings import add_warnings
from flowgraph.record import Config
from flowgraph.store.store import Store


def _says(out: str, start: str) -> bool:
    """Whether a line of the output starts with those words."""
    return any(line.startswith(start) for line in out.splitlines())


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
    """The said with the warnings its command adds.

    Those of a landing and of a release go before what the said already holds on the error
    output, so the last line of a run that exits non-zero stays its error, which fgraph mcp
    answers as the refusal. A landing that makes its tag answers the warnings of the install and
    of the push after that of the gate, as a release does.
    """
    if args.command == "land":
        head = unchecked_warning(config) if _says(said.out, "landed ") else ""
        if _says(said.out, "tagged "):
            head += undelivered_warnings(config)
        said = replace(said, warning=head + said.warning)
    if args.command == "release" and _says(said.out, "tagged "):
        said = replace(said, warning=undelivered_warnings(config) + said.warning)
    if args.command == "add":
        warned = add_warnings(args, config, said.out, path.parent)
        said = replace(said, warning=said.warning + warned)
    if args.command == "start":
        warned = passing_warning(said.out, store, path, open_git, cwd, config, run_red)
        said = replace(said, warning=said.warning + warned)
    return said
