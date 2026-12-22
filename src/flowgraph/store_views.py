"""The store a command reads: composed over the record's worktrees, then viewed by its flags."""

import argparse
from functools import partial
from pathlib import Path

from flowgraph.development.branch_age import aged
from flowgraph.development.commit import OpenGit
from flowgraph.development.remembered_git import remembered
from flowgraph.development.scope import scope_in, within, worktree_of_item
from flowgraph.development.worktrees import across_worktrees
from flowgraph.output_format import OutputFormat
from flowgraph.record import Config, Now
from flowgraph.status.started_days import day_counted
from flowgraph.status.timed import timed
from flowgraph.store.store import OpenStore, Store


def composed(path: Path, open_git: OpenGit, open_store: OpenStore) -> Store:
    """The store of the record at path, across its worktrees and scoped to the work they hold."""
    open_git = remembered(open_git)
    return within(
        across_worktrees(open_store(path), path, open_git, open_store),
        partial(scope_in, path, open_git),
        partial(worktree_of_item, path, open_git),
    )


def viewed(store: Store, args: argparse.Namespace, config: Config, now: Now) -> Store:
    """The store with the views its command and flags ask for: aged rows, days counted, times."""
    store = aged(store, config.development, now)
    if args.command in ("status", "watch"):
        store = day_counted(store, config.limits.started, now)
    if args.command == "status" and (
        (args.format == OutputFormat.JSON and not args.short) or args.times
    ):
        store = timed(store, now)
    return store
