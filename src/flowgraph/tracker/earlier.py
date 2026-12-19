"""The states fgraph can have sent to a counterpart since the one it last wrote: pure."""

from collections.abc import Mapping

from flowgraph.record.listing import Bucket

# The buckets of the flow in order; a removed item is read as a completed one.
FLOW = (Bucket.BACKLOG.value, Bucket.IN_PROGRESS.value, Bucket.COMPLETED.value)


def sent_since(kept: str, bucket: str | None, states: Mapping[str, str]) -> tuple[str, ...]:
    """The mapped states of the buckets after the first one mapped to the kept state and before
    the bucket now, the bucket now left out; a removed item counts as a completed one.

    None when the kept state maps to no bucket of the flow, when the bucket now is not one of
    the flow or does not come after it, or when no bucket between has a mapped state.
    """
    now = Bucket.COMPLETED.value if bucket == Bucket.REMOVED.value else str(bucket)
    kept_at = [at for at, name in enumerate(FLOW) if states.get(name) == kept]
    if not kept_at or now not in FLOW:
        return ()
    between = FLOW[kept_at[0] + 1 : FLOW.index(now)]
    return tuple(states[name] for name in between if name in states)


def accepted_states(
    kept: str, bucket: str | None, states: Mapping[str, str], also: Mapping[str, tuple[str, ...]]
) -> tuple[str, ...]:
    """The states besides its own a counterpart may hold and still be stepped: the kept state and
    those sent_since gives, then the list of each bucket one of them is mapped to.

    The list of the bucket now is left out: it is read as the bucket, never written over.
    """
    written = (kept, *sent_since(kept, bucket, states))
    lists = (
        state
        for name, held in states.items()
        if held in written and name != bucket
        for state in also.get(name, ())
    )
    return tuple(dict.fromkeys((*written, *lists)))
