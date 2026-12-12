"""The command fgraph land runs from its arguments: the decision given, then the landing.

Split from `flowgraph.parser.command`, which follows what it says with the tracker.
"""

import argparse
from pathlib import Path

from flowgraph.command.land import land_item
from flowgraph.development import RunGate
from flowgraph.development.commit import OpenGit, Said
from flowgraph.parser.stated import decision_given
from flowgraph.record import Config, Now
from flowgraph.status.watch import Wait
from flowgraph.store.store import Store
from flowgraph.tracker.port import OpenTracker


def land_said(
    args: argparse.Namespace,
    store: Store,
    now: Now,
    record: Path,
    open_git: OpenGit,
    config: Config,
    run_gate: RunGate,
    cwd: Path,
    open_tracker: OpenTracker,
    wait: Wait,
) -> Said:
    """Land the work item the arguments name, with the decision they give; raises its refusal.

    A pull request is opened in the tracker open_tracker opens, when the configuration sets one;
    the re-reads of a completion that merges later are paced by wait.
    """
    decision = decision_given(args, store, cwd, open_git)
    return land_item(
        args.id,
        args.message,
        store,
        now,
        record,
        open_git,
        config,
        run_gate,
        decision,
        open_tracker=open_tracker,
        wait=wait,
    )
