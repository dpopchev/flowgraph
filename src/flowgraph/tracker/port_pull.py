"""The pull-request types of the tracker port: the repository a pull request is opened in, the
states it is held in, and the callables that open, find, approve and complete one.

Data and aliases alone, imported back by flowgraph.tracker.port, which keeps the refusing stubs.
"""

from collections.abc import Callable
from dataclasses import dataclass, field
from enum import Enum

from flowgraph.work_item.external_name import ExternalName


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
    linked to, none for a record-pull-request, which is linked to no work item."""

    repository: Repository
    source: str
    target: str
    title: str
    linked: ExternalName | None


class MergeKind(Enum):
    """How a completion merges a pull request: as the repository defaults to, the way of a
    landing (S-0283), or always with a merge commit, the way of a record-pull-request, since a
    squash or a rebase would leave main holding commits its remote lacks."""

    REPOSITORY_DEFAULT = "repository-default"
    MERGE_COMMIT = "merge-commit"


class Policy(Enum):
    """What a policy of the repository waits for when it refuses a completion: a required build
    queued or running (BUILD_PENDING, which comes true by itself), a required build failed, a
    review a person gives, or a policy the tracker did not tell apart (OTHER)."""

    BUILD_PENDING = "build-pending"
    BUILD_FAILED = "build-failed"
    REVIEW = "review"
    OTHER = "other"


@dataclass(frozen=True)
class Active:
    """A pull request open in the tracker, waiting for its merge: its url, its number there, the
    full sha of the last commit of its source branch the tracker holds, and the id of its project
    as the tracker keeps it, empty when the answer gave none (not compared)."""

    url: str
    number: int
    source_commit: str
    project_id: str = field(default="", compare=False)


# Open the pull request asked, never set to complete itself nor to move the counterpart at its
# merge, and return it. Raises TokenRefusedError when the tracker refuses the token, TrackerError
# when it refuses or fails otherwise.
OpenPullRequest = Callable[[PullRequestAsked], Active]


@dataclass(frozen=True)
class Completed:
    """A pull request the tracker merged: its url, the full sha of its merge commit, and the full
    sha of the last commit of its source branch, empty when the answer gave none (not compared)."""

    url: str
    merge_commit: str
    source_commit: str = field(default="", compare=False)


@dataclass(frozen=True)
class Abandoned:
    """A pull request abandoned in the tracker, which may be reactivated there: its url."""

    url: str


# Approve the pull request as the owner of the token. Raises TokenRefusedError when the tracker
# refuses the token, PolicyRefusedError when a policy of the repository refuses the vote,
# TrackerError when it refuses or fails otherwise.
ApprovePullRequest = Callable[[Repository, Active], None]

# Complete the pull request, merging it as the kind asks, and never moving the work items it
# links. Raises as ApprovePullRequest does, for the completion.
CompletePullRequest = Callable[[Repository, Active, MergeKind], None]

# A pull request of a branch as the tracker holds it, by its state.
PullRequest = Active | Completed | Abandoned

# Find the latest pull request from the branch, by its name, in the repository: none when there
# is none. Raises TokenRefusedError when the tracker refuses the token, TrackerError when it
# refuses or fails otherwise.
FindPullRequest = Callable[[Repository, str], PullRequest | None]
