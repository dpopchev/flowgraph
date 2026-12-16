"""The tracker a landing through a pull request is opened in: its table, its port, its repository,
and the call of the port that a token it refuses is said of."""

from collections.abc import Callable
from dataclasses import dataclass

from flowgraph.record.tracker import Tracker
from flowgraph.tracker.port import ExternalName, Port, Repository, TokenRefusedError
from flowgraph.tracker.push import token_refused


@dataclass(frozen=True)
class Tracked:
    """A landing through a pull request in the tracker: the tracker table, its port opened, the
    repository of the remote main tracks, and the title of the pull request and the external
    name of the counterpart it is linked to, none for a record-pull-request."""

    tracker: Tracker
    port: Port
    repository: Repository
    title: str
    linked: ExternalName | None
    approves: bool = False
    """Whether the landing approves and completes its pull request, under approver agent."""


def called[T](tracked: Tracked, call: Callable[[], T]) -> T:
    """What the call of the tracker answers; a token it refuses is said naming its key and file."""
    try:
        return call()
    except TokenRefusedError as refused:
        raise token_refused(refused, tracked.tracker) from refused
