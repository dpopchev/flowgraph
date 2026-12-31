"""The layers a configuration turns on, each a value: the commits, the development, the delivery.

The development holds its keys as values too: the limit of the work items started at once, how
a landing merges and the gate it runs. The delivery holds the steps a landing takes after it:
the push of main and the tag at the close of a Feature.
"""

from dataclasses import dataclass, field
from enum import Enum
from typing import assert_never


@dataclass(frozen=True)
class Git:
    """The commits of the record: fgraph commits every write of it, or none."""

    commit: bool


@dataclass(frozen=True)
class Parallel:
    """The most work items started at once: a whole number of 1 or more."""

    most: int


@dataclass(frozen=True)
class Unlimited:
    """No limit of the work items started at once: a value of the limit, not a missing one."""


# The one value of no limit.
UNLIMITED = Unlimited()

# How many work items are started at once: at most that many, or as many as are started.
Limit = Parallel | Unlimited


class Merge(Enum):
    """How a landing merges the branch of a work item into main; each is its word in the file."""

    MERGE_COMMIT = "merge-commit"
    SQUASH = "squash"
    FAST_FORWARD = "fast-forward"
    PULL_REQUEST = "pull-request"


class Driver(Enum):
    """Who drives the development: a developer by default, or an agent; each is its file word."""

    DEVELOPER = "developer"
    AGENT = "agent"


class Approver(Enum):
    """Who approves a landing: the agent, by default, or the developer; each is its file word."""

    AGENT = "agent"
    DEVELOPER = "developer"


class Mode(Enum):
    """Where a work item is developed: on its own branch, or on main; each is its file word.

    `branch` makes a branch and a worktree at its start and merges it at its landing; `trunk` makes
    none: the work item is started, worked and completed on main, one at a time.
    """

    BRANCH = "branch"
    TRUNK = "trunk"


@dataclass(frozen=True)
class Gated:
    """The gate of a landing: one command line, run through the shell, never a blank one."""

    command: str


@dataclass(frozen=True)
class Ungated:
    """No gate of a landing: a value of the gate, not a missing one."""


# The one value of no gate.
UNGATED = Ungated()

# What a landing runs before main moves: that command, or nothing.
Gate = Gated | Ungated


@dataclass(frozen=True)
class BumpedBy:
    """The bump of a release: one command line that holds `{version}`, run through the shell."""

    command: str


@dataclass(frozen=True)
class NotBumped:
    """No bump of a release: a value of the bump, not a missing one."""


# The one value of no bump.
NOT_BUMPED = NotBumped()

# What a release runs before it tags: that command, or nothing.
Bumping = BumpedBy | NotBumped


@dataclass(frozen=True)
class InstalledBy:
    """The install a delivery ends by: one command line, run through the shell."""

    command: str


@dataclass(frozen=True)
class NotInstalled:
    """No install after a delivery: a value of the install, not a missing one."""


# The one value of no install.
NOT_INSTALLED = NotInstalled()

# What a landing and a release end by running: that command, or nothing.
Installing = InstalledBy | NotInstalled


@dataclass(frozen=True)
class MaxDays:
    """The most days the branch of a work item lives before status says so: 1 or more."""

    days: int


@dataclass(frozen=True)
class NoMax:
    """No age of a branch to say: a value of the age, not a missing one."""


# The one value of no age.
NO_MAX = NoMax()

# How old a branch may be before status says so: that many days, or no age.
BranchMax = MaxDays | NoMax


def age_text(branch_max: BranchMax) -> str | None:
    """The age as the file writes it, `1d`; None for no age."""
    match branch_max:
        case MaxDays(days):
            return f"{days}d"
        case NoMax():
            return None
        case _ as unreachable:
            assert_never(unreachable)


@dataclass(frozen=True)
class Development:
    """The development beside the source code: turned on, or off, and its keys as written.

    The limit, the merge, the gate, the driver, the mode, the age of a branch, the approver and the
    lint are keys of the development: none says anything while it is off.
    """

    enabled: bool
    parallel: Limit
    merge: Merge
    gate: Gate
    driver: Driver = field(default=Driver.DEVELOPER, kw_only=True)
    mode: Mode = field(default=Mode.BRANCH, kw_only=True)
    branch_max: BranchMax = field(default=NO_MAX, kw_only=True)
    approver: Approver = field(default=Approver.AGENT, kw_only=True)
    test_paths: tuple[str, ...] = field(default=("tests/",), kw_only=True)
    shared_paths: tuple[str, ...] = field(default=("README.md", "docs/"), kw_only=True)
    lint: str | None = field(default=None, kw_only=True)


def branched(development: Development) -> bool:
    """Whether the start of a work item makes its branch: the development on, the mode branch."""
    return development.enabled and development.mode is Mode.BRANCH


class TagAt(Enum):
    """Which closes a landing tags main at; each is its word in the file.

    `feature-close` tags the close of a Feature alone; `close` tags that and a work item that
    stands alone at its landing; `none` tags nothing.
    """

    FEATURE_CLOSE = "feature-close"
    CLOSE = "close"
    NONE = "none"


class InstallAt(Enum):
    """When `delivery.install` runs; each is its word in the file.

    `landing-and-release` runs it at each landing and each release, as before the key;
    `release` runs it at a release, and at a landing that makes its tag, so a landing that makes
    no tag installs nothing.
    """

    LANDING_AND_RELEASE = "landing-and-release"
    RELEASE = "release"


class MainTakes(Enum):
    """How the remote main takes the commits of main; each is its word in the file.

    `push` takes a push of main; `pull-request` takes a pull request alone, so the commits of the
    record reach it by a record-pull-request.
    """

    PUSH = "push"
    PULL_REQUEST = "pull-request"


@dataclass(frozen=True)
class Delivery:
    """What a landing takes after the write that completes its work item.

    Main pushed, or not; and main tagged with its next version at the close its `tag` names: a
    Feature, a work item that stands alone too, or never. A step of a landing, so it says
    nothing while the development is off. The `bump` is a step of a release, not of a landing;
    the `install` ends both.

    `[delivery] bump` is the command line a release runs, with `{version}` put in place, before
    it tags; it has no default, so left out a release bumps nothing. `[delivery] install` is the
    command line a landing and a release end by running, with no default; `install_at` is
    `landing-and-release` or `release`. `[delivery] push = true` pushes main once a landing is
    whole; false by default. `[delivery] tag` tags main at `feature-close`, `close` (a work item
    alone too) or never, `none`, the default. `[delivery] main` is how the remote main takes the
    commits of main: `push` unless it names `pull-request`.
    """

    push: bool
    tag: TagAt
    # The command a release runs, with the version, before it tags; keyword-only, off by default.
    bump: Bumping = field(default=NOT_BUMPED, kw_only=True)
    # The command a landing and a release end by running; keyword-only, off by default.
    install: Installing = field(default=NOT_INSTALLED, kw_only=True)
    # When the install runs; keyword-only, at each landing and release by default.
    install_at: InstallAt = field(default=InstallAt.LANDING_AND_RELEASE, kw_only=True)
    # How the remote main takes the commits of main; keyword-only, a push by default.
    main: MainTakes = field(default=MainTakes.PUSH, kw_only=True)
    # Who approves a release; keyword-only, the agent by default.
    approver: Approver = field(default=Approver.AGENT, kw_only=True)
