"""The said of a tracker command: the write it makes, committed, and the failure it raises."""

from pathlib import Path

from flowgraph.development.commit import OpenGit, Said, commit_written
from flowgraph.record import Config
from flowgraph.store.store import Store
from flowgraph.tracker import push_written
from flowgraph.tracker.port import OpenTracker


def push_said(
    store: Store, config: Config, open_tracker: OpenTracker, record: Path, open_git: OpenGit
) -> Said:
    """Push the counterparts, commit the names they were given and say the lines of the push.

    When the tracker fails midway, the names got before are committed, then its failure is
    raised, so the restore of a refusal does not take them back.
    """
    pushed = push_written(store, config.tracker, open_tracker)
    said = commit_written(pushed.written, store, record, open_git, config)
    if pushed.failure is not None:
        raise pushed.failure
    return said
