"""The area and the iteration of the counterparts where the keys are unset: those of the team.

A pure core: the one read of the team is injected, and made only when tracker.team is set and
a key is unset, so a record with both keys set, or with no team, makes no call.
"""

from dataclasses import dataclass, replace

from flowgraph.record.config import ConfigError
from flowgraph.record.config_key import TRACKER_AREA, TRACKER_ITERATION
from flowgraph.record.tracker import Tracker
from flowgraph.tracker.port_team import ReadTeam, TeamDefaults


@dataclass(frozen=True)
class Resolved:
    """A tracker table with its area and iteration filled from the team where they were unset,
    and where each came from, as a key (`tracker.area`) or the team (`tracker.team NAME`); a
    source is none for a value that stays unset."""

    tracker: Tracker
    area_from: str | None
    iteration_from: str | None

    def missing(self) -> tuple[str, ...]:
        """The key of the area and of the iteration the team gave none for, a team being set."""
        if self.tracker.team is None:
            return ()
        unset = ((TRACKER_AREA, self.area_from), (TRACKER_ITERATION, self.iteration_from))
        return tuple(key for key, source in unset if source is None)


def _source(held: str | None, key: str, given: str | None, team: str | None) -> str | None:
    """Where a value comes from: its key when set, the team when that gave it, else none."""
    if held is not None:
        return key
    return None if given is None or team is None else f"tracker.team {team}"


def resolved(tracker: Tracker, read_team: ReadTeam) -> Resolved:
    """The tracker with an unset area or iteration filled from its team, a set key winning.

    The team is read once, and only when tracker.team is set and a key is unset. Raises what
    read_team raises.
    """
    unset = tracker.area is None or tracker.iteration is None
    team = tracker.team
    given = read_team(team) if team is not None and unset else TeamDefaults(None, None)
    return Resolved(
        replace(
            tracker,
            area=tracker.area if tracker.area is not None else given.area,
            iteration=tracker.iteration if tracker.iteration is not None else given.iteration,
        ),
        _source(tracker.area, TRACKER_AREA, given.area, team),
        _source(tracker.iteration, TRACKER_ITERATION, given.iteration, team),
    )


def area_under(tracker: Tracker, read_team: ReadTeam) -> str:
    """The area the counterparts are read under: tracker.area, else the area of the team.

    The team is read once, and only when the area is unset and tracker.team is set. Raises
    ConfigError naming tracker.area, and the team when set, when neither gives one, and what
    read_team raises.
    """
    if tracker.area is not None:
        return tracker.area
    team = tracker.team
    given = read_team(team).area if team is not None else None
    if given is None:
        how = "" if team is None else f", or give the team {team} one"
        raise ConfigError(f"the read needs {TRACKER_AREA}: set it with fgraph config set{how}")
    return given


def source_lines(done: Resolved) -> str:
    """The lines that say where the area and the iteration of a plan came from, after its rows.

    Empty when no team is set, or when both keys are set so the team was not read; a value the
    team gave none for is printed as `-`.
    """
    team = done.tracker.team
    if team is None or (done.area_from, done.iteration_from) == (TRACKER_AREA, TRACKER_ITERATION):
        return ""
    unset = f"tracker.team {team}"
    return (
        f"# area: {done.tracker.area or '-'} ({done.area_from or unset})\n"
        f"# iteration: {done.tracker.iteration or '-'} ({done.iteration_from or unset})\n"
    )
