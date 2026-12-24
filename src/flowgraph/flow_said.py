"""The text of fgraph flow: the flow of the whole record, or of the term --about names."""

from argparse import Namespace
from datetime import datetime
from pathlib import Path

from flowgraph.about.carried import term_files_here
from flowgraph.development.commit import OpenGit
from flowgraph.record import Config
from flowgraph.status.flow_report import flow_output
from flowgraph.status.flow_term import flow_term_output
from flowgraph.status.next import start_limit_of
from flowgraph.store.store import Store


def flow_said(
    args: Namespace, store: Store, at: datetime, record: Path, cwd: Path, git: OpenGit, cfg: Config
) -> str:
    """The flow of the whole record, or of the term --about names, its git read in cwd."""
    asked = (args.weeks, args.last, args.format)
    if args.about is None:
        return flow_output(store, at, *asked)
    tree = git(cwd)
    changes = (lambda since: []) if tree is None else tree.changes_since

    def files(name: str) -> list[str]:
        return [each.path for each in term_files_here(name, store, cwd, git, record)]

    return flow_term_output(store, at, *asked, args.about, start_limit_of(cfg), files, changes)
