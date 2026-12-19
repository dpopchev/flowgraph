"""The tracker table of the configuration as plain data: `[tracker]` of config.toml.

Split from `flowgraph.record.config`, which builds the configuration and holds it as `tracker`.
"""

from collections.abc import Mapping
from dataclasses import dataclass, field

from flowgraph.record.config_file import Resolution, TrackerName, TrackerTable
from flowgraph.record.config_key import tracker_state, tracker_state_also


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


def mapping_clash(table: TrackerTable) -> str | None:
    """The line that says one state is named under two keys, None when none is.

    Only the list is judged: a state of it that a state key names, the key of its own bucket
    included, is refused naming both keys. Two state keys may name one state, as a record of
    an earlier release may hold, and a state repeated in the list is no clash.
    """
    keys = {
        tracker_state("backlog"): table.state_backlog,
        tracker_state("in-progress"): table.state_in_progress,
        tracker_state_also("in-progress"): None,
        tracker_state("completed"): table.state_completed,
        tracker_state("removed"): table.state_removed,
    }
    also = tracker_state_also("in-progress")
    for state in _split(table.state_in_progress_also):
        clash = [key for key, held in keys.items() if held == state]
        if clash:
            first, second = sorted((also, clash[0]), key=list(keys).index)
            return f"{second} names {state}, which {first} names too: a state is one bucket"
    return None


def make_tracker(table: TrackerTable) -> Tracker:
    """The tracker of the table: its name, and the type of each kind that has one."""
    types = {
        "feature": table.type_feature,
        "story": table.type_story,
        "bug": table.type_bug,
        "spike": table.type_spike,
        "upkeep": table.type_upkeep,
        "risk": table.type_risk,
    }
    states = {
        "backlog": table.state_backlog,
        "in-progress": table.state_in_progress,
        "completed": table.state_completed,
        "removed": table.state_removed,
    }
    tags = {
        "feature": table.tag_feature,
        "story": table.tag_story,
        "bug": table.tag_bug,
        "spike": table.tag_spike,
        "upkeep": table.tag_upkeep,
        "risk": table.tag_risk,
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
        states_also={"in-progress": _split(table.state_in_progress_also)},
    )
