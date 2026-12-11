"""The push of a record to its tracker: which counterparts to create, in which order, with what.

A pure core: it is given the items of the record as plain rows and the tracker table of the
configuration, and says what each counterpart is created with. It refuses as the plan does,
before anything is sent, and makes no call itself.
"""

from collections.abc import Iterable, Mapping
from dataclasses import dataclass, replace

from flowgraph.record.config import ConfigError
from flowgraph.record.config_key import TRACKER_NAME
from flowgraph.record.tracker import Tracker
from flowgraph.tracker.plan import PlanRow, plan_text
from flowgraph.tracker.port import Counterpart, ExternalName, TrackerAccess


@dataclass(frozen=True)
class PushRow:
    """An item of the record the push covers: its id, kind, bucket and title, the id of the
    Feature it is under, none for a Feature or a work item under none, and the external name of
    its counterpart, none before it has one."""

    id: str
    kind: str
    bucket: str | None
    title: str
    under: str | None
    external_name: str | None = None


@dataclass(frozen=True)
class ToCreate:
    """A counterpart to create: the id and the kind of its item, the id of the Feature whose
    counterpart is its parent, and what it is created with, its parent not yet named."""

    id: str
    kind: str
    under: str | None
    counterpart: Counterpart


def tracker_access(tracker: Tracker) -> TrackerAccess:
    """What the tracker of the record is opened with.

    Raises ConfigError naming the key to set when the record names no tracker.
    """
    if tracker.name is None:
        raise ConfigError(f"no tracker is set: set {TRACKER_NAME} with fgraph config set")
    return TrackerAccess(tracker.name)


def names_held(rows: Iterable[PushRow]) -> dict[str, ExternalName]:
    """The external name of each item that has one, under its id."""
    return {row.id: ExternalName(row.external_name) for row in rows if row.external_name}


def to_create(rows: Iterable[PushRow], tracker: Tracker) -> list[ToCreate]:
    """The counterparts to create, the Features first, then the work items by id.

    An item that has an external name has its counterpart already, so none is created for it.
    Raises ConfigError as the plan does, naming the key to set, when the record names no
    tracker, or no type for the kind of an item, or no state for its bucket.
    """
    listed = list(rows)
    plan_text((PlanRow(row.id, row.kind, row.bucket) for row in listed), tracker)
    unnamed = [row for row in listed if row.external_name is None]
    ordered = sorted(unnamed, key=lambda row: (row.kind != "feature", row.id))
    return [
        ToCreate(
            row.id,
            row.kind,
            row.under,
            Counterpart(
                row.title,
                tracker.types[row.kind],
                tracker.states[str(row.bucket)],
                tracker.tags.get(row.kind),
                tracker.area,
                tracker.iteration,
                None,
            ),
        )
        for row in ordered
    ]


def named_under(each: ToCreate, names: Mapping[str, ExternalName]) -> Counterpart:
    """The counterpart to create, its parent the external name of the counterpart of its Feature.

    A counterpart under no Feature, or under one with no name yet, keeps no parent.
    """
    parent = None if each.under is None else names.get(each.under)
    return replace(each.counterpart, parent=parent)
