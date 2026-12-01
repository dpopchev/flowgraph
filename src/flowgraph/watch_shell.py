"""The shell of `fgraph watch`: it writes the frames of the status on the record, read anew."""

import argparse
from collections.abc import Callable

from flowgraph.record import Config
from flowgraph.record.location import Now
from flowgraph.record.store import Store
from flowgraph.status.buckets import shown_buckets
from flowgraph.status.next import start_limit
from flowgraph.status.terminal import Height, Width
from flowgraph.status.tops import tops_asked, tops_of
from flowgraph.status.view import watch_item
from flowgraph.status.watch import Wait, framed, make_pace, watch

# Write text to a stream; what it returns is ignored, so a stream's write and a list's append fit.
Write = Callable[[str], object]


def watch_frames(
    args: argparse.Namespace,
    store: Store,
    write: Write,
    wait: Wait,
    width: Width,
    height: Height,
    config: Config,
    now: Now,
) -> None:
    """Write the frames of watch on the record: each its head, then what status lists then.

    A frame opens with the progress of the record and its time, the clock now gives.

    A frame is cut to the width and the height the terminal has then and replaces the one
    before it; without a width it is whole and follows it. The configuration sets how many
    lines a frame counts as able to start and the buckets a frame lists. Raises PaceError when
    the seconds or the count asked for are no positive number; no frame is written then.
    """
    pace = make_pace(args.seconds, args.count)
    tops = tops_asked(tops_of(config.status), every=args.all, backlog=args.backlog)
    limit = start_limit(config.development)
    shown = shown_buckets(config.watch)

    def read_frame() -> str:
        return framed(watch_item(store, tops, limit, shown, now()), width(), height())

    watch(read_frame, write, wait, pace)
