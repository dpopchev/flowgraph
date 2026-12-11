"""The port of the tracker: what a counterpart is created with, and the callables that create it,
and what a pull request is opened with, and the callable that opens it.

Data and named aliases alone: the adapter behind them is wired at the entry point, and a test
gives a fake that keeps to the behaviour each alias lists.
"""

from collections.abc import Callable
from dataclasses import dataclass, field

from flowgraph.item.external import ExternalName
from flowgraph.record.config import ConfigError
from flowgraph.record.config_file import TrackerName
from flowgraph.tracker.port_text import Text, WriteText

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
    "OpenPullRequest",
    "OpenTracker",
    "PolicyRefusedError",
    "Port",
    "PullRequest",
    "PullRequestAsked",
    "ReadCounterparts",
    "Repository",
    "Seen",
    "Step",
    "StepCounterpart",
    "Text",
    "TokenRefusedError",
    "TrackerAccess",
    "TrackerError",
    "WriteText",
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


class PolicyRefusedError(TrackerError):
    """An approval or a completion a policy of the repository refuses; its message is the one
    the tracker gave, never the token."""


# Create the counterpart in its state, under its parent when it names one, and return the
# external name the tracker gave it. Raises TokenRefusedError when the tracker refuses the
# token, TrackerError when it refuses or fails otherwise.
CreateCounterpart = Callable[[Counterpart], ExternalName]


@dataclass(frozen=True)
class Step:
    """What the counterpart of an item is brought to: its state, the tag of its kind (none when
    the kind has none), the tag of a blocked counterpart and whether the item is blocked."""

    name: ExternalName
    state: str
    kind_tag: str | None
    blocked_tag: str
    blocked: bool


# Bring the counterpart the step names to its state and tags: read it, write only what differs,
# and keep any other tag it holds. Raises TokenRefusedError when the tracker refuses the token,
# TrackerError when it refuses or fails otherwise.
StepCounterpart = Callable[[Step], None]


@dataclass(frozen=True)
class Repository:
    """The git repository of Azure DevOps a pull request is opened in: the organization and the
    project it is in, and its name."""

    organization: str
    project: str
    name: str


@dataclass(frozen=True)
class PullRequestAsked:
    """What a pull request is opened with: the repository, the branch it merges and the branch
    it merges into, each by its name, its title, and the external name of the counterpart it is
    linked to."""

    repository: Repository
    source: str
    target: str
    title: str
    linked: ExternalName


@dataclass(frozen=True)
class Active:
    """A pull request open in the tracker, waiting for its merge: its url, its number there and
    the full sha of the last commit of its source branch the tracker holds."""

    url: str
    number: int
    source_commit: str


# Open the pull request asked, never set to complete itself nor to move the counterpart at its
# merge, and return it. Raises TokenRefusedError when the tracker refuses the token, TrackerError
# when it refuses or fails otherwise.
OpenPullRequest = Callable[[PullRequestAsked], Active]


@dataclass(frozen=True)
class Completed:
    """A pull request the tracker merged: its url, and the full sha of its merge commit."""

    url: str
    merge_commit: str


@dataclass(frozen=True)
class Abandoned:
    """A pull request abandoned in the tracker, which may be reactivated there: its url."""

    url: str


# Approve the pull request as the owner of the token. Raises TokenRefusedError when the tracker
# refuses the token, PolicyRefusedError when a policy of the repository refuses the vote,
# TrackerError when it refuses or fails otherwise.
ApprovePullRequest = Callable[[Repository, Active], None]

# Complete the pull request, merging it with the strategy the repository defaults to, and never
# moving the work items it links. Raises as ApprovePullRequest does, for the completion.
CompletePullRequest = Callable[[Repository, Active], None]

# A pull request of a branch as the tracker holds it, by its state.
PullRequest = Active | Completed | Abandoned

# Find the latest pull request from the branch, by its name, in the repository: none when there
# is none. Raises TokenRefusedError when the tracker refuses the token, TrackerError when it
# refuses or fails otherwise.
FindPullRequest = Callable[[Repository, str], PullRequest | None]


def _opens_none(asked: PullRequestAsked) -> Active:
    """The open of a pull request in a tracker that opens none: a refusal (exit 2)."""
    raise TrackerError(f"the tracker opens no pull request for {asked.source}")


def _finds_none(repository: Repository, branch: str) -> PullRequest | None:
    """The find of a pull request in a tracker that holds none: a refusal (exit 2)."""
    raise TrackerError(f"the tracker finds no pull request of {branch} in {repository.name}")


def _approves_none(repository: Repository, active: Active) -> None:
    """The approval of a pull request in a tracker that approves none: a refusal (exit 2)."""
    raise TrackerError(f"the tracker approves no pull request of {repository.name}")


def _completes_none(repository: Repository, active: Active) -> None:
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


@dataclass(frozen=True)
class Port:
    """What an open tracker gives: the creation of a counterpart, the step of one, the open, the
    find, the approval and the completion of a pull request, the read of all, the text write."""

    create: CreateCounterpart
    step: StepCounterpart
    open_pull_request: OpenPullRequest = _opens_none
    find_pull_request: FindPullRequest = _finds_none
    approve_pull_request: ApprovePullRequest = _approves_none
    complete_pull_request: CompletePullRequest = _completes_none
    read_all: ReadCounterparts = _reads_none
    write_text: WriteText = _writes_none


# Open the tracker the access names: its port. Raises TrackerError when it cannot be opened.
OpenTracker = Callable[[TrackerAccess], Port]
