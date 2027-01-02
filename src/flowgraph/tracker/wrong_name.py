"""The changed items of a move told apart: those to step, and the warning of those whose external
name is no counterpart of the tracker."""

from collections.abc import Sequence

from flowgraph.record.config_file import TrackerName
from flowgraph.record.tracker import no_counterpart
from flowgraph.tracker.push import PushRow


def told_apart(
    before: Sequence[PushRow], after: Sequence[PushRow], tracker: TrackerName | None
) -> tuple[list[str], str]:
    """The ids of the items with an external name that the move changed and whose name the
    tracker takes, then the [WARN] line of each changed item whose name it refuses, in id order."""
    held = {row.id: (row.bucket, row.blocked) for row in before}
    changed = sorted(
        row.id
        for row in after
        if row.external_name and held.get(row.id) != (row.bucket, row.blocked)
    )
    names = {row.id: str(row.external_name) for row in after if row.external_name}
    reasons = {each: no_counterpart(names[each], tracker) for each in changed}
    warned = "".join(
        f"[WARN] {each}: {reason}, so its counterpart is not stepped\n"
        for each, reason in reasons.items()
        if reason is not None
    )
    return [each for each in changed if reasons[each] is None], warned
