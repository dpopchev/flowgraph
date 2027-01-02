"""The push of a record to its tracker: which counterparts to create, in which order, with what.

A pure core: it is given the items of the record as plain rows and the tracker table of the
configuration, and says what each counterpart is created with. It refuses as the plan does,
before anything is sent, and makes no call itself.
"""

from collections.abc import Callable, Iterable, Mapping
from dataclasses import dataclass, replace
from pathlib import Path

from flowgraph.record.config import ConfigError
from flowgraph.record.config_key import (
    TRACKER_AREA,
    TRACKER_ITERATION,
    TRACKER_NAME,
    TRACKER_ORGANIZATION,
    TRACKER_PROJECT,
    TRACKER_TOKEN_FILE,
)
from flowgraph.record.tracker import Tracker, no_counterpart
from flowgraph.tracker.plan import PlanRow, plan_text
from flowgraph.tracker.port import Counterpart, ExternalName, TokenRefusedError, TrackerAccess
from flowgraph.work_item.external_name import ExternalNameError
from flowgraph.work_kind import WorkKind

# Read the token the file holds; raises TrackerError naming the file when it holds none.
ReadToken = Callable[[Path], str]


@dataclass(frozen=True)
class PushRow:
    """An item of the record the push covers: its id, kind, bucket and title, the id of the
    Feature it is under, none for a Feature or a work item under none, and the external name of
    its counterpart, none before it has one, whether it is blocked, and its description."""

    id: str
    kind: str
    bucket: str | None
    title: str
    under: str | None
    external_name: str | None = None
    blocked: bool = False
    description: str = ""


@dataclass(frozen=True)
class ToCreate:
    """A counterpart to create: the id and the kind of its item, the id of the Feature whose
    counterpart is its parent, and what it is created with, its parent not yet named."""

    id: str
    kind: str
    under: str | None
    counterpart: Counterpart


@dataclass(frozen=True)
class Place:
    """Where the counterparts of the record are: the organization and the project of the
    tracker, and the area and the iteration in it, each set."""

    organization: str
    project: str
    area: str
    iteration: str


def _set(value: str | None, key: str) -> str:
    """The value of a key of the tracker table a push needs; raises ConfigError naming the key."""
    if value is None:
        raise ConfigError(f"the push needs {key}: set it with fgraph config set")
    return value


def place_of(tracker: Tracker) -> Place:
    """Where the counterparts of the record are, as its tracker table sets it.

    Raises ConfigError naming the first key unset, of the organization, the project, the area
    and the iteration in that order.
    """
    return Place(
        _set(tracker.organization, TRACKER_ORGANIZATION),
        _set(tracker.project, TRACKER_PROJECT),
        _set(tracker.area, TRACKER_AREA),
        _set(tracker.iteration, TRACKER_ITERATION),
    )


def access_of(tracker: Tracker, read_token: ReadToken) -> TrackerAccess:
    """What the tracker of the record is opened with, its token read through read_token.

    Needs only the organization, the project and the token file: the area and the iteration may
    still come from the team. Raises ConfigError naming the key to set when the record names no
    tracker, or the organization, the project or tracker.token-file is unset; read_token raises
    for its file.
    """
    if tracker.name is None:
        raise ConfigError(f"no tracker is set: set {TRACKER_NAME} with fgraph config set")
    organization = _set(tracker.organization, TRACKER_ORGANIZATION)
    project = _set(tracker.project, TRACKER_PROJECT)
    path = Path(_set(tracker.token_file, TRACKER_TOKEN_FILE))
    return TrackerAccess(tracker.name, organization, project, read_token(path))


def token_refused(refused: TokenRefusedError, tracker: Tracker) -> TokenRefusedError:
    """The refusal of the token, naming the key and the file it was read from."""
    return TokenRefusedError(
        f"the token read from {tracker.token_file} ({TRACKER_TOKEN_FILE}) is refused: {refused}"
    )


def names_held(rows: Iterable[PushRow]) -> dict[str, ExternalName]:
    """The external name of each item that has one, under its id."""
    return {row.id: ExternalName(row.external_name) for row in rows if row.external_name}


def check_names(rows: Iterable[PushRow], tracker: Tracker) -> None:
    """Raise ExternalNameError naming every item whose external name is no counterpart."""
    wrong = [
        f"{row.id}: {said}"
        for row in sorted(rows, key=lambda row: (row.kind != WorkKind.FEATURE, row.id))
        if row.external_name is not None
        and (said := no_counterpart(row.external_name, tracker.name)) is not None
    ]
    if wrong:
        raise ExternalNameError("; ".join(wrong))


def to_create(rows: Iterable[PushRow], tracker: Tracker) -> list[ToCreate]:
    """The counterparts to create, the Features first, then the work items by id.

    An item that has an external name has its counterpart already, so none is created for it.
    Raises ConfigError as the plan does, naming the key to set, when the record names no
    tracker, or no type for the kind of an item, or no state for its bucket, then as place_of
    does.
    """
    listed = list(rows)
    plan_text((PlanRow(row.id, row.kind, row.bucket) for row in listed), tracker)
    place = place_of(tracker)
    unnamed = [row for row in listed if row.external_name is None]
    ordered = sorted(unnamed, key=lambda row: (row.kind != WorkKind.FEATURE, row.id))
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
                place.area,
                place.iteration,
                None,
                row.description,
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
