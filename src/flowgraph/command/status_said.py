"""fgraph status: the text or the document of the record, with the outside items in progress that
the last pull kept, read from local/outside.toml and never from the tracker (S-0363)."""

import argparse
from pathlib import Path

from flowgraph.development.commit import Said
from flowgraph.record import Config, Now
from flowgraph.status import status_output, tops_asked, tops_of
from flowgraph.status.next import start_limit_of
from flowgraph.status.outside import Outside
from flowgraph.status.terminal import Width
from flowgraph.store.store import Store
from flowgraph.tracker.snapshot_file import read_snapshot


def status_said(
    args: argparse.Namespace, store: Store, config: Config, record: Path, now: Now, width: Width
) -> Said:
    """Run fgraph status on the record: the tops the flags and the configuration give, the limit
    of started, and the snapshot beside the record aged to the time now gives.

    No port of the tracker is opened and no token is read. Raises ConfigError naming
    local/outside.toml when it holds no snapshot.
    """
    limit = start_limit_of(config)
    tops = tops_asked(tops_of(config.status), every=args.all, backlog=args.backlog)
    outside = Outside(read_snapshot(record), now())
    return Said(status_output(store, tops, args.format, width(), limit, args.short, outside))
