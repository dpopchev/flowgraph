"""The steps of a move: which counterparts to bring in step, from the rows before and after it.

Pure: the rows of the push are given, the steps come back; nothing is sent.
"""

from collections.abc import Sequence

from flowgraph.record.tracker import Tracker
from flowgraph.tracker.drift_field import DriftField
from flowgraph.tracker.earlier import accepted_states
from flowgraph.tracker.last import Last
from flowgraph.tracker.plan import PlanRow, plan_text
from flowgraph.tracker.port import ExternalName, Step
from flowgraph.tracker.push import PushRow
from flowgraph.work_kind import WorkKind


def _changed(before: Sequence[PushRow] | None, after: Sequence[PushRow]) -> list[PushRow]:
    """The rows with an external name that were not before, or whose bucket or blocked flag did
    change; with no rows before, every row with an external name."""
    held = {row.id: row for row in before or ()}
    return [
        row
        for row in after
        if row.external_name
        and (
            before is None
            or row.id not in held
            or (held[row.id].bucket, held[row.id].blocked) != (row.bucket, row.blocked)
        )
    ]


def _accepted(row: PushRow, last: Last, tracker: Tracker) -> tuple[str, ...]:
    """The states besides its own a counterpart may hold and still be stepped: the one last
    written, those a move can have sent since and the lists of their buckets; none when it is
    not known."""
    state = last.get(str(row.external_name), {}).get(DriftField.STATE)
    if state is None:
        return ()
    return accepted_states(state, row.bucket, tracker.states, tracker.states_also)


def steps_of(
    before: Sequence[PushRow] | None,
    after: Sequence[PushRow],
    tracker: Tracker,
    last: Last | None = None,
) -> list[Step]:
    """A Step per item that has an external name and whose bucket or blocked flag changed.

    The Features come first, then the rest by id. With no rows before, every named item is
    stepped. Raises ConfigError as the plan does when the record names no tracker, no type for
    the kind of a changed item or no state for its bucket. Each step accepts the state last
    written of its counterpart, as last gives it, with the list of each bucket whose written
    state it accepts, and leaves the counterpart in a state its
    bucket lists as read as it.
    """
    changed = sorted(
        _changed(before, after), key=lambda row: (row.kind != WorkKind.FEATURE, row.id)
    )
    plan_text((PlanRow(row.id, row.kind, row.bucket) for row in changed), tracker)
    return [
        Step(
            ExternalName(str(row.external_name)),
            tracker.states[str(row.bucket)],
            tracker.tags.get(row.kind),
            tracker.tag_blocked,
            row.blocked,
            _accepted(row, last or {}, tracker),
            tracker.states_also.get(str(row.bucket), ()),
        )
        for row in changed
    ]
