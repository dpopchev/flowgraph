"""fgraph tracker plan, which reads the team only when tracker.team is set and a key is unset.

The shell of `flowgraph.tracker.team`: the plan is as `plan_output` gives it, its area and
iteration filled from the team, then the lines that say where each came from. It takes no lock
and writes nothing.
"""

from flowgraph.development.commit import Said
from flowgraph.record import Config
from flowgraph.store.store import Store
from flowgraph.tracker import plan_output
from flowgraph.tracker.port import OpenTracker, Port, TokenRefusedError
from flowgraph.tracker.port_team import TeamDefaults
from flowgraph.tracker.push import access_of, token_refused
from flowgraph.tracker.team import resolved, source_lines
from flowgraph.tracker.token import read_token


def plan_said(store: Store, config: Config, open_tracker: OpenTracker) -> Said:
    """The plan of the counterparts, with the area and the iteration of the team where a key is
    unset and tracker.team is set, and where each came from after the rows.

    With no team, or both keys set, no call is made and no token read. Raises ConfigError as
    plan_output does, before any call, and as access_of does, naming tracker.token-file when it
    is unset, TokenMissingError when no token can be read, and the TrackerError of the read.
    """
    tracker = config.tracker
    plan_output(store, tracker)
    opened: list[Port] = []

    def read_team(team: str) -> TeamDefaults:
        if not opened:
            opened.append(open_tracker(access_of(tracker, read_token)))
        return opened[0].read_team(team)

    try:
        done = resolved(tracker, read_team)
    except TokenRefusedError as refused:
        raise token_refused(refused, tracker) from refused
    return Said(plan_output(store, done.tracker) + source_lines(done))
