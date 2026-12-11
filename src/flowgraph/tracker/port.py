"""The port of the tracker: what a counterpart is created with, and the callables that create it.

Data and named aliases alone: the adapter behind them is wired at the entry point, and a test
gives a fake that keeps to the behaviour each alias lists.
"""

from collections.abc import Callable
from dataclasses import dataclass, field

from flowgraph.item.external import ExternalName
from flowgraph.record.config import ConfigError
from flowgraph.record.config_file import TrackerName

__all__ = [
    "Counterpart",
    "CreateCounterpart",
    "ExternalName",
    "OpenTracker",
    "TokenRefusedError",
    "TrackerAccess",
    "TrackerError",
]


@dataclass(frozen=True)
class Counterpart:
    """What the counterpart of an item is created with: its title, the mapped type, state and
    tags, the area and the iteration of the record, and the name of its parent, none for a
    Feature or a work item under no Feature."""

    title: str
    type: str
    state: str
    tags: str | None
    area: str
    iteration: str
    parent: ExternalName | None


@dataclass(frozen=True)
class TrackerAccess:
    """What the tracker is opened with: the tracker the record names, the organization and the
    project of it the counterparts are in, and the token it is opened with.

    The token is kept out of the repr and the equality of the access, so neither shows it.
    """

    name: TrackerName
    organization: str
    project: str
    token: str = field(default="", repr=False, compare=False)


class TrackerError(ConfigError):
    """A call the tracker refused or that failed, said as a refusal of the push (exit 2)."""


class TokenRefusedError(TrackerError):
    """A token the tracker refused; its message never holds the token."""


# Create the counterpart in its state, under its parent when it names one, and return the
# external name the tracker gave it. Raises TokenRefusedError when the tracker refuses the
# token, TrackerError when it refuses or fails otherwise.
CreateCounterpart = Callable[[Counterpart], ExternalName]

# Open the tracker the access names: the callable that creates a counterpart in it. Raises
# TrackerError when it cannot be opened.
OpenTracker = Callable[[TrackerAccess], CreateCounterpart]
