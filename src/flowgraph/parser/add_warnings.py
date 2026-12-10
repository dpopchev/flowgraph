"""The warnings an add writes on stderr: the untagged of a work item, the unguarded of a Task."""

import argparse

from flowgraph.parser.process_term import process_term_warning
from flowgraph.parser.unguarded import unguarded_warning
from flowgraph.parser.untagged import untagged_warning
from flowgraph.record import Config


def add_warnings(args: argparse.Namespace, config: Config, out: str) -> str:
    """The warnings of the add the arguments name, its output out read; "" when it warns of none."""
    untagged = untagged_warning(args.kind, getattr(args, "about", None), out)
    texts = tuple(getattr(args, name, "") or "" for name in ("title", "output", "description"))
    unguarded = unguarded_warning(
        args.kind,
        getattr(args, "guard", False),
        texts,
        config.development.enabled,
        config.development.test_paths,
        out,
    )
    process = process_term_warning(args.kind, getattr(args, "name", "") or "", out)
    return untagged + unguarded + process
