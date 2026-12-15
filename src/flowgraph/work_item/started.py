"""The time a work item was started, or that it never was."""

from dataclasses import dataclass
from datetime import datetime


@dataclass(frozen=True)
class NeverStarted:
    """The started time of a work item completed from Backlog: it was never started, and no time
    is made up for it. Only a Risk that holds no Task is completed so."""


# The one value of never started.
NEVER_STARTED = NeverStarted()

# The time a work item was started, or never started.
Started = datetime | NeverStarted
