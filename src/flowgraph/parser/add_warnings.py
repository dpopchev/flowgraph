"""The warnings an add writes on stderr: the untagged of a work item, the unguarded and bare names
of a Task."""

import argparse
from pathlib import Path

from flowgraph.development.named_sha import words_read_as_paths
from flowgraph.development.spike_task import spike_task_asked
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
    enabled = config.development.enabled
    parent = getattr(args, "parent", None) or ""
    built = spike_task_asked(parent, getattr(args, "check", None), enabled)
    guard = getattr(args, "guard", False) or (args.kind == "task" and built)
    unguarded = unguarded_warning(
        args.kind, guard, texts, enabled, config.development.test_paths, out
    )
    bare = bare_warnings(args.kind, getattr(args, "description", "") or "", out, root)
    verb = title_verb_warning(args.kind, getattr(args, "title", "") or "", out)
    process = process_term_warning(args.kind, getattr(args, "name", "") or "", out)
    spike = spike_guard_warning(args.kind, guard, texts, enabled, out)
    return untagged + unguarded + bare + verb + process + spike


SPIKE_GUARD = (
    "fgraph: warning: {task} is a guard Task of a Spike whose brief reads as paths: {words}; "
    "fgraph complete asks its commit to change one of them: write the brief without them\n"
)


def spike_guard_warning(
    kind: str, guard: bool, texts: tuple[str, ...], enabled: bool, out: str
) -> str:
    """The warning of the add of a guard Task of a Spike whose brief reads as paths, else "".

    The development is on, the Task a guard and its added line `added T-nnnn to Q-nnnn`; the words
    are those fgraph complete reads, so it warns of what that would refuse (B-0183).
    """
    if not enabled or not guard or kind != "task":
        return ""
    added = next((line.split() for line in out.splitlines() if line.startswith("added ")), [])
    words = words_read_as_paths(texts)
    if len(added) < 4 or not added[3].startswith("Q-") or not words:
        return ""
    return SPIKE_GUARD.format(task=added[1], words=", ".join(words))


def bare_warnings(kind: str, description: str, out: str, root: Path) -> str:
    """The line of each bare name of a Task's description, its ID read from out; "" for none."""
    if kind != "task":
        return ""
    added = next((line for line in out.splitlines() if line.startswith("added ")), None)
    if added is None:
        return ""
    task = added.removeprefix("added ").split()[0]
    return "".join(bare_warning(task, pair) for pair in bare_names((description,), root))
