"""The port of the tracker for the team: the defaults it gives, and the callable that reads them.

Split from `flowgraph.tracker.port`, which gives the read on its Port and names these again; the
refusal of a tracker that reads no team stays there, beside TrackerError.
"""

from collections.abc import Callable
from dataclasses import dataclass


@dataclass(frozen=True)
class TeamDefaults:
    """What a team gives: its default area path and its current iteration path, each none when
    the team gives none."""

    area: str | None
    iteration: str | None


# Read the defaults of the team of the name. Raises TokenRefusedError when the tracker refuses
# the token, TrackerError when it refuses or fails otherwise.
ReadTeam = Callable[[str], TeamDefaults]
