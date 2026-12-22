"""The steps of a push: each counterpart brought in step in turn, those left as they are and
those the tracker does not hold kept apart, and the words said of them."""

from collections.abc import Collection, Iterable, Mapping, Sequence
from dataclasses import dataclass, field

from flowgraph.tracker.drift import Gone
from flowgraph.tracker.drift_field import DriftField
from flowgraph.tracker.last import Last, flag
from flowgraph.tracker.port import ExternalName, GoneError, Port, Step, TrackerError


@dataclass(frozen=True)
class Left:
    """A counterpart a step left as it is: the item, its name, the state the tracker holds and
    the state the record implies."""

    id: str
    name: ExternalName
    held: str
    implied: str


@dataclass
class Stepped:
    """What the steps of a push did so far: what was last written of each counterpart, those
    left as they are, those gone and how many the tracker held."""

    last: Last = field(default_factory=dict)
    left: list[Left] = field(default_factory=list)
    gone: list[Gone] = field(default_factory=list)
    held: int = 0


def step_each(port: Port, steps: Iterable[Step], ids: Mapping[str, str], into: Stepped) -> None:
    """Step each counterpart through the port, in order, and keep what came of it in into.

    A counterpart stepped has its state and its blocked flag kept as last written; one left as
    it is is kept in left, and one the tracker does not hold in gone, its last-written values
    untouched and none created in its place; the steps after it are taken. Any other failure,
    a TokenRefusedError included, ends the steps as raised, what was done kept in into.
    """
    for each in steps:
        try:
            held = port.step(each)
        except GoneError:
            into.gone.append(Gone(ids[each.name], str(each.name)))
            continue
        into.held += 1
        if held is not None:
            into.left.append(Left(ids[each.name], each.name, held, each.state))
            continue
        written: dict[str, str] = {
            DriftField.STATE: each.state,
            DriftField.BLOCKED: flag(each.blocked),
        }
        into.last.setdefault(each.name, {}).update(written)


def none_held(stepped: Stepped, created: Collection[str]) -> TrackerError | None:
    """The failure of a push whose steps the tracker held none of, two or more of them of
    counterparts named before the push: a wrong organization or project answers so too.

    A counterpart created by the push counts as held only when its step found it.
    """
    before = [each for each in stepped.gone if each.id not in created]
    if stepped.held or len(before) < 2:
        return None
    return TrackerError(
        f"the tracker holds none of the {len(stepped.gone)} counterparts of the record"
        " -- check tracker.organization and tracker.project of the configuration"
    )


def gone_lines(gone: Sequence[Gone]) -> str:
    """The [WARN] line of each counterpart the tracker does not hold, in the order given."""
    return "".join(
        f"[WARN] {each.id} {each.name} gone: the tracker does not hold it, deleted or out of "
        "reach of the token -- nothing is created in its place\n"
        for each in gone
    )
