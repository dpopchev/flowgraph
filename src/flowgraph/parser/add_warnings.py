"""The warnings an add writes on stderr: the untagged of a work item, the unguarded and bare names
of a Task."""

import argparse
from pathlib import Path

from flowgraph.parser.bare_name import bare_names, bare_warning
from flowgraph.parser.process_term import process_term_warning
from flowgraph.parser.title_verb import title_verb_warning
from flowgraph.parser.unguarded import unguarded_warning
from flowgraph.parser.untagged import untagged_warning
from flowgraph.record import Config


def add_warnings(args: argparse.Namespace, config: Config, out: str, root: Path) -> str:
    """The warnings of the add the arguments name, its output out read; "" when it warns of none.

    The bare names of a Task's description are read under the root of the repository.
    """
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
    bare = bare_warnings(args.kind, getattr(args, "description", "") or "", out, root)
    verb = title_verb_warning(args.kind, getattr(args, "title", "") or "", out)
    process = process_term_warning(args.kind, getattr(args, "name", "") or "", out)
    return untagged + unguarded + bare + verb + process


def bare_warnings(kind: str, description: str, out: str, root: Path) -> str:
    """The line of each bare name of a Task's description, its ID read from out; "" for none."""
    if kind != "task":
        return ""
    added = next((line for line in out.splitlines() if line.startswith("added ")), None)
    if added is None:
        return ""
    task = added.removeprefix("added ").split()[0]
    return "".join(bare_warning(task, pair) for pair in bare_names((description,), root))
