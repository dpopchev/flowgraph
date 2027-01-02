"""The tracker table of the configuration as plain data: `[tracker]` of config.toml.

Split from `flowgraph.record.config`, which builds the configuration and holds it as `tracker`.
"""

import json
import re
from collections.abc import Mapping
from dataclasses import dataclass, field

from flowgraph.record.config_file import Resolution, TrackerName, TrackerTable
from flowgraph.record.config_key import TRACKER_BUCKETS, tracker_state, tracker_state_also
from flowgraph.record.layers import Approver
from flowgraph.record.listing import Bucket
from flowgraph.work_kind import WorkKind

# What the id of a work item of Azure DevOps is said as, in the record: AB#12.
AZURE_PREFIX = "AB#"


def no_counterpart(name: str, tracker: TrackerName | None) -> str | None:
    """The words that say the name is no counterpart of the tracker; None where it is one,
    and where no tracker is named."""
    match tracker:
        case None:
            return None
        case TrackerName.AZURE_DEVOPS:
            if re.fullmatch(f"{AZURE_PREFIX}[1-9][0-9]*", name):
                return None
            said = json.dumps(name, ensure_ascii=False)
            takes = f"which takes {AZURE_PREFIX} and a number"
            return f"external name {said} is no counterpart of {tracker.value}, {takes}"


@dataclass(frozen=True)
class Tracker:
    """The tracker table of the configuration: the tracker the record names, none when unset."""

    name: TrackerName | None
    types: Mapping[str, str]
    states: Mapping[str, str]
    tags: Mapping[str, str]
    tag_blocked: str
    area: str | None
    iteration: str | None
    organization: str | None = None
    project: str | None = None
    token_file: str | None = None
    tag_new: str = "fgraph"
    resolution_text: Resolution = Resolution.ASK
    team: str | None = None
    # Who pushes the record to the tracker: a session, or the developer alone.
    approver: Approver = Approver.AGENT
    # The further states read as each bucket; the state of `states` is the one written.
    states_also: Mapping[str, tuple[str, ...]] = field(default_factory=dict)


def bucket_of(tracker: Tracker, state: str) -> str | None:
    """The bucket a state seen in the tracker is read as, None when no key maps it.

    The READ side of the mapping: the state of `states` and each of `states_also` of a bucket,
    compared exactly, case kept. `states` alone is the state written for a bucket. Where two
    state keys name one state, the first bucket in the order backlog, in progress, completed,
    removed is given.
    """
    for bucket in (*tracker.states, *tracker.states_also):
        if state == tracker.states.get(bucket) or state in tracker.states_also.get(bucket, ()):
            return bucket
    return None


def _split(text: str | None) -> tuple[str, ...]:
    """The names of a list of states: split on commas, each stripped; none for none."""
    return () if text is None else tuple(each.strip() for each in text.split(","))


def _named(table: TrackerTable) -> dict[str, tuple[str, ...]]:
    """The states each key of the mapping names, in the order of the keys: for each bucket its
    state key, then its list."""
    named: dict[str, tuple[str, ...]] = {}
    for bucket in TRACKER_BUCKETS:
        field_of = bucket.replace("-", "_")
        state = getattr(table, f"state_{field_of}")
        named[tracker_state(bucket)] = () if state is None else (state,)
        named[tracker_state_also(bucket)] = _split(getattr(table, f"state_{field_of}_also"))
    return named


def reads_as(tracker: Tracker, state: str, bucket: str) -> bool:
    """Whether a state seen in the tracker is read as the bucket: the state of its key or one of
    its list, compared exactly, case kept.

    Unlike bucket_of it tells each bucket a state is mapped to, so a state two state keys name,
    as completed and removed both Done, reads as both.
    """
    return state == tracker.states.get(bucket) or state in tracker.states_also.get(bucket, ())


def mapping_clash(table: TrackerTable) -> str | None:
    """The line that says one state is named under two keys, None when none is.

    Only the lists are judged: a state of a list that another key names, a state key or a list,
    is refused naming both keys. Two state keys may name one state, as a record of an earlier
    release may hold, and a state repeated in a list is no clash.
    """
    named = _named(table)
    for key, states in named.items():
        for state in states if key.endswith("-also") else ():
            other = next((k for k, held in named.items() if k != key and state in held), None)
            if other is not None:
                first, second = sorted((key, other), key=list(named).index)
                return f"{second} names {state}, which {first} names too: a state is one bucket"
    return None


def make_tracker(table: TrackerTable) -> Tracker:
    """The tracker of the table: its name, and the type of each kind that has one."""
    named = _named(table)
    types = {
        WorkKind.FEATURE: table.type_feature,
        WorkKind.STORY: table.type_story,
        WorkKind.BUG: table.type_bug,
        WorkKind.SPIKE: table.type_spike,
        WorkKind.UPKEEP: table.type_upkeep,
        WorkKind.RISK: table.type_risk,
    }
    states = {
        Bucket.BACKLOG: table.state_backlog,
        Bucket.IN_PROGRESS: table.state_in_progress,
        Bucket.COMPLETED: table.state_completed,
        Bucket.REMOVED: table.state_removed,
    }
    tags = {
        WorkKind.FEATURE: table.tag_feature,
        WorkKind.STORY: table.tag_story,
        WorkKind.BUG: table.tag_bug,
        WorkKind.SPIKE: table.tag_spike,
        WorkKind.UPKEEP: table.tag_upkeep,
        WorkKind.RISK: table.tag_risk,
    }
    return Tracker(
        name=table.name,
        types={kind: kept for kind, kept in types.items() if kept is not None},
        states={bucket: kept for bucket, kept in states.items() if kept is not None},
        tags={kind: kept for kind, kept in tags.items() if kept is not None},
        tag_blocked=table.tag_blocked,
        area=table.area,
        iteration=table.iteration,
        organization=table.organization,
        project=table.project,
        token_file=table.token_file,
        tag_new=table.tag_new,
        resolution_text=table.resolution_text,
        team=table.team,
        approver=table.approver,
        states_also={bucket: named[tracker_state_also(bucket)] for bucket in TRACKER_BUCKETS},
    )
