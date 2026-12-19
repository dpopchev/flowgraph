"""The port of the tracker: what a counterpart is created with, and the callables that create it,
and what a pull request is opened with, and the callable that opens it.

Data and named aliases alone: the adapter behind them is wired at the entry point, and a test
gives a fake that keeps to the behaviour each alias lists.
"""

from collections.abc import Callable
from dataclasses import dataclass, field

from flowgraph.record.config_file import TrackerName
from flowgraph.tracker.port_pull import (
    Abandoned,
    Active,
    ApprovePullRequest,
    Completed,
    CompletePullRequest,
    FindPullRequest,
    MergeKind,
    OpenPullRequest,
    Policy,
    PullRequest,
    PullRequestAsked,
    Repository,
)
from flowgraph.tracker.port_team import ReadTeam, TeamDefaults
from flowgraph.tracker.port_text import Text, WriteText
from flowgraph.work_item.external_name import ExternalName

__all__ = [
    "Abandoned",
    "Active",
    "ApprovePullRequest",
    "CompletePullRequest",
    "Completed",
    "Counterpart",
    "CreateCounterpart",
    "ExternalName",
    "FindPullRequest",
    "GoneError",
    "MergeKind",
    "OpenPullRequest",
    "OpenTracker",
    "Policy",
    "PolicyRefusedError",
    "Port",
    "PullRequest",
    "PullRequestAsked",
    "ReadCounterparts",
    "ReadTeam",
    "Repository",
    "Seen",
    "Step",
    "StepCounterpart",
    "TeamDefaults",
    "Text",
    "TokenRefusedError",
    "TrackerAccess",
    "TrackerError",
    "WriteText",
]


@dataclass(frozen=True)
class Counterpart:
    """What the counterpart of an item is created with: its title, the mapped type, state and
    tags, the area and the iteration of the record, the name of its parent, none for a
    Feature or a work item under no Feature, and its description as plain text, empty when none."""

    title: str
    type: str
    state: str
    tags: str | None
    area: str
    iteration: str
    parent: ExternalName | None
    description: str = ""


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


class TrackerError(Exception):
    """A call the tracker refused or that failed, said as a refusal of the push (exit 2)."""


class TokenRefusedError(TrackerError):
    """A token the tracker refused; its message never holds the token."""


class GoneError(TrackerError):
    """A counterpart the tracker does not hold: its read answered not found, which is what a
    deleted one gives and what one the token cannot read gives; its message the failure as
    any other, so a caller that does not step over it ends as it does on any failure."""


class PolicyRefusedError(TrackerError):
    """An approval or a completion a policy of the repository refuses; its message is the one
    the tracker gave, never the token, and its policy what it waits for (OTHER when not told)."""

    def __init__(self, message: str, policy: Policy = Policy.OTHER) -> None:
        super().__init__(message)
        self.policy = policy


# Create the counterpart in its state, under its parent when it names one, and return the
# external name the tracker gave it. Raises TokenRefusedError when the tracker refuses the
# token, TrackerError when it refuses or fails otherwise.
CreateCounterpart = Callable[[Counterpart], ExternalName]


@dataclass(frozen=True)
class Step:
    """What the counterpart of an item is brought to: its state, the tag of its kind (none when
    the kind has none), the tag of a blocked counterpart, whether the item is blocked, the
    states besides its own the counterpart may hold and still be stepped, empty for any, and the
    states the tracker lists as its bucket (read_as): a counterpart in one is left in it."""

    name: ExternalName
    state: str
    kind_tag: str | None
    blocked_tag: str
    blocked: bool
    accepted: tuple[str, ...] = ()
    read_as: tuple[str, ...] = ()


# Bring the counterpart the step names to its state and tags: read it, write only what differs,
# and keep any other tag it holds. A counterpart in a state of read_as keeps that state, its tags
# written still, and None is returned. With accepted set, a counterpart in a state neither the
# step's, an accepted one nor one of read_as is read and left as it is, and that state is
# returned; else None.
# Raises TokenRefusedError when the tracker refuses the token, GoneError when it does not hold
# the counterpart, TrackerError when it refuses or fails otherwise.
StepCounterpart = Callable[[Step], str | None]


def _opens_none(asked: PullRequestAsked) -> Active:
    """The open of a pull request in a tracker that opens none: a refusal (exit 2)."""
    raise TrackerError(f"the tracker opens no pull request for {asked.source}")


def _finds_none(repository: Repository, branch: str) -> PullRequest | None:
    """The find of a pull request in a tracker that holds none: a refusal (exit 2)."""
    raise TrackerError(f"the tracker finds no pull request of {branch} in {repository.name}")


def _approves_none(repository: Repository, active: Active) -> None:
    """The approval of a pull request in a tracker that approves none: a refusal (exit 2)."""
    raise TrackerError(f"the tracker approves no pull request of {repository.name}")


def _completes_none(repository: Repository, active: Active, kind: MergeKind) -> None:
    """The completion of a pull request in a tracker that completes none: a refusal (exit 2)."""
    raise TrackerError(f"the tracker completes no pull request of {repository.name}")


@dataclass(frozen=True)
class Seen:
    """A counterpart as the tracker holds it now: its name, type, title, description, state,
    tags and area, all as text, and who changed it last and when, as the tracker says them."""

    name: ExternalName
    type: str
    title: str
    description: str
    state: str
    tags: str
    area: str
    changed_by: str
    changed_at: str


# Read every counterpart under the area, in no order. Raises TokenRefusedError when the tracker
# refuses the token, TrackerError when it refuses or fails otherwise.
ReadCounterparts = Callable[[str], tuple[Seen, ...]]


def _reads_none(area: str) -> tuple[Seen, ...]:
    """The read of the counterparts in a tracker that reads none: a refusal (exit 2)."""
    raise TrackerError(f"the tracker reads no counterpart under {area}")


def _writes_none(text: Text) -> None:
    """The write of a text in a tracker that writes none: a refusal (exit 2)."""
    raise TrackerError(f"the tracker writes no text of {text.name}")


def _reads_no_team(team: str) -> TeamDefaults:
    """The read of a team in a tracker that reads none: a refusal (exit 2)."""
    raise TrackerError(f"the tracker reads no team {team}")


@dataclass(frozen=True)
class Port:
    """What an open tracker gives: the creation of a counterpart, the step of one, the open, the
    find, the approval and the completion of a pull request, the read of all, the text write,
    the read of a team."""

    create: CreateCounterpart
    step: StepCounterpart
    open_pull_request: OpenPullRequest = _opens_none
    find_pull_request: FindPullRequest = _finds_none
    approve_pull_request: ApprovePullRequest = _approves_none
    complete_pull_request: CompletePullRequest = _completes_none
    read_all: ReadCounterparts = _reads_none
    write_text: WriteText = _writes_none
    read_team: ReadTeam = _reads_no_team


# Open the tracker the access names: its port. Raises TrackerError when it cannot be opened.
OpenTracker = Callable[[TrackerAccess], Port]
