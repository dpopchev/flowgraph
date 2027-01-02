"""The tracker a record mirrors its items in: the plan of their counterparts, and their push."""

from collections.abc import Mapping
from dataclasses import dataclass, field, replace

from flowgraph.edge_kind import EdgeKind
from flowgraph.feature import BlockedFeature
from flowgraph.feature.state import named_feature
from flowgraph.graph import nodes_and_edges
from flowgraph.item.commands import Written
from flowgraph.item.id import parse_work_item_id_of_any_kind
from flowgraph.parent import parse_feature_id
from flowgraph.record.config import ConfigError
from flowgraph.record.tracker import Tracker
from flowgraph.risk import RISK
from flowgraph.status.buckets import BUCKETS
from flowgraph.status.rows import held_rows_by_id
from flowgraph.store.store import HELD_KINDS, Store
from flowgraph.task import StateName
from flowgraph.tracker.description import described
from flowgraph.tracker.drift import Gone
from flowgraph.tracker.drift_field import DriftField
from flowgraph.tracker.last import Last, merged
from flowgraph.tracker.plan import KINDS, PlanRow, plan_text
from flowgraph.tracker.port import ExternalName, OpenTracker, Port, TokenRefusedError, TrackerError
from flowgraph.tracker.push import (
    PushRow,
    ToCreate,
    access_of,
    check_names,
    named_under,
    names_held,
    to_create,
    token_refused,
)
from flowgraph.tracker.step import steps_of
from flowgraph.tracker.stepping import Left, Stepped, none_held, step_each
from flowgraph.tracker.team import resolved
from flowgraph.tracker.token import read_token
from flowgraph.work_item.external import named_work_item
from flowgraph.work_item.external_name import held_external_name
from flowgraph.work_kind import WorkKind

# The message of the commit of the names a push keeps.
MESSAGE = "chore: keep the external names of the counterparts pushed"


def plan_output(store: Store, tracker: Tracker) -> str:
    """The plan of the counterparts of the Features and work items; nothing is written.

    Raises ConfigError as plan_text does.
    """
    rows = [PlanRow(row.id, row.kind, row.bucket) for row in push_rows(store)]
    return plan_text(rows, tracker)


def _external_names(store: Store) -> dict[str, ExternalName]:
    """The external name of every Feature and work item that has one, under its id."""
    names = {
        row.id: held_external_name(row.external_name)
        for row in held_rows_by_id(store).values()
        if row.external_name
    }
    for text in store.features.find_feature_ids():
        held = store.features.load_feature(parse_feature_id(text)).external_name
        if held is not None:
            names[text] = held
    return names


def _blocked_ids(store: Store) -> frozenset[str]:
    """The id of every work item and Feature that is blocked."""
    blocked = {row.id for row in held_rows_by_id(store).values() if row.state == StateName.BLOCKED}
    for text in store.features.find_feature_ids():
        if isinstance(store.features.load_feature(parse_feature_id(text)), BlockedFeature):
            blocked.add(text)
    return frozenset(blocked)


def push_rows(store: Store) -> list[PushRow]:
    """Every Feature and work item of the record as a row of the push, in no order."""
    nodes, edges = nodes_and_edges(store)
    under = {start: end for kind, start, end in edges if kind == EdgeKind.UNDER}
    names, blocked = _external_names(store), _blocked_ids(store)
    rows = [
        PushRow(
            str(node["id"]),
            str(node["kind"]),
            node["bucket"],
            str(node["title"]),
            under.get(str(node["id"])),
            names.get(str(node["id"])),
            str(node["id"]) in blocked,
            described(store, str(node["id"]), str(node["kind"])),
        )
        for node in nodes
        if node["kind"] in KINDS and node["kind"] != WorkKind.RISK
    ]
    buckets = {state: bucket for bucket, states in BUCKETS for state in states}
    rows += [
        PushRow(
            risk.id,
            WorkKind.RISK.value,
            buckets[risk.state],
            risk.title,
            risk.parent or None,
            names.get(risk.id),
            risk.id in blocked,
            described(store, risk.id, WorkKind.RISK),
        )
        for risk in store.find_work_item_rows(RISK)
    ]
    return rows


def _keep_name(
    store: Store, elsewhere: Mapping[str, Store], each: ToCreate, name: ExternalName
) -> None:
    """Save the item of the counterpart created, holding the name the tracker gave it.

    A work item elsewhere holds under its id is loaded from and saved to the store it gives, the
    record of the worktree its Tasks are written in; any other item to the store of the record.
    """
    if each.kind == WorkKind.FEATURE:
        feature = store.features.load_feature(parse_feature_id(each.id))
        store.features.save_feature(named_feature(feature, name))
        return
    held = elsewhere.get(each.id, store)
    item = held.load_work_item(parse_work_item_id_of_any_kind(each.id, HELD_KINDS))
    held.save_work_item(named_work_item(item, name))


@dataclass(frozen=True)
class Pushed:
    """What a push wrote, the names of the counterparts it created, the failure of the
    tracker that ended it early, none when every counterpart was created, the counterparts
    it left as they are and those the tracker does not hold."""

    written: Written
    failure: TrackerError | None = None
    last: Last = field(default_factory=dict)
    left: tuple[Left, ...] = ()
    gone: tuple[Gone, ...] = ()


def _pushed(
    created: Mapping[str, ExternalName],
    last: Last,
    failure: TrackerError | None = None,
    stepped: Stepped | None = None,
) -> Pushed:
    """The write of the names created, a line each, what was last written of each counterpart
    and the failure, naming what was kept."""
    out = "".join(f"{item}\t{name}\n" for item, name in created.items())
    left, gone = (tuple(stepped.left), tuple(stepped.gone)) if stepped else ((), ())
    if failure is None:
        return Pushed(Written(out, MESSAGE), None, last, left, gone)
    kept = ", ".join(created) or "none"
    told = TrackerError(f"{failure} -- the names of the counterparts created are kept: {kept}")
    return Pushed(Written(out, MESSAGE), told, last, left, gone)


def push_written(
    store: Store,
    tracker: Tracker,
    open_tracker: OpenTracker,
    elsewhere: Mapping[str, Store],
    kept: Last | None = None,
) -> Pushed:
    """Create the counterpart of each Feature and work item, and keep its name on its item.

    The Features are created first, so a work item is created under the counterpart of its
    Feature, the name it holds or the one just given. An item that has a name is skipped. Each
    item created is saved with its external name, a work item elsewhere holds in the store it
    gives under its id, the record of the worktree of a started one; what the write says is a
    line per counterpart, its id and its name. A TrackerError of the tracker ends the push: the
    names got before it are kept and the failure is given back with them, a refused token
    naming the key and the file it was read from. The token is read from the file
    tracker.token-file names. An unset area or iteration is the team's when tracker.team is set,
    read once before any create. Raises ConfigError as the plan does, and TokenMissingError,
    before the tracker is opened, so nothing is sent then. Once every counterpart is created, each
    named item is brought in step through the port: its counterpart is read and written only
    where its state or its tags differ, so a second push writes nothing; a counterpart whose
    state is neither the one its item implies nor the one kept (the last written) is left as it
    is, given back in Pushed.left with its last-written value untouched; a counterpart the
    tracker does not hold is given back in Pushed.gone, not created again and its last-written
    value untouched, and the steps after it are taken; but when two or more counterparts named
    before the push are gone and the tracker held no other, the push ends as failed, since a
    wrong organization or project answers so too; any other failure of a step ends the push as
    a create's.
    """
    rows = push_rows(store)
    plan_text((PlanRow(row.id, row.kind, row.bucket) for row in rows), tracker)
    check_names(rows, tracker)
    opened: list[Port] = []

    def port_of() -> Port:
        """The port of the tracker, opened at the first call and kept."""
        if not opened:
            opened.append(open_tracker(access_of(tracker, read_token)))
        return opened[0]

    try:
        fixed = resolved(tracker, lambda team: port_of().read_team(team))
    except TokenRefusedError as refused:
        return _pushed({}, {}, token_refused(refused, tracker))
    except TrackerError as failure:
        return _pushed({}, {}, failure)
    if fixed.missing():
        keys = " and ".join(fixed.missing())
        raise ConfigError(
            f"the push needs {keys}: set it with fgraph config set, "
            f"or give the team {tracker.team} one"
        )
    creating = to_create(rows, fixed.tracker)
    port = port_of()
    names = names_held(rows)
    created: dict[str, ExternalName] = {}
    last: Last = {}
    for each in creating:
        try:
            name = port.create(named_under(each, names))
        except TokenRefusedError as refused:
            return _pushed(created, last, token_refused(refused, tracker))
        except TrackerError as failure:
            return _pushed(created, last, failure)
        names[each.id] = created[each.id] = name
        last[name] = {
            DriftField.TITLE: each.counterpart.title,
            DriftField.STATE: each.counterpart.state,
        }
        _keep_name(store, elsewhere, each, name)
    named = [replace(row, external_name=names.get(row.id)) for row in rows]
    ids = {str(row.external_name): row.id for row in named if row.external_name}
    stepped = Stepped(last)
    try:
        step_each(port, steps_of(None, named, tracker, merged(kept or {}, last)), ids, stepped)
    except TokenRefusedError as refused:
        return _pushed(created, last, token_refused(refused, tracker), stepped)
    except TrackerError as failure:
        return _pushed(created, last, failure, stepped)
    if (none := none_held(stepped, created)) is not None:
        return _pushed(created, last, none)
    return _pushed(created, last, None, stepped)


__all__ = ["KINDS", "Left", "PlanRow", "Pushed", "plan_output", "plan_text", "push_written"]
