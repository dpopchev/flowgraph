"""The tracker table of the configuration as plain data: `[tracker]` of config.toml.

Split from `flowgraph.record.config`, which builds the configuration and holds it as `tracker`.
"""

from collections.abc import Mapping
from dataclasses import dataclass

from flowgraph.record.config_file import Resolution, TrackerName, TrackerTable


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
    )
