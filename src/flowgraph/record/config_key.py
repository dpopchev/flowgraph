"""The dotted names of the keys of the configuration, as a refusal and a listing name them.

Split from `flowgraph.record.config`, which offers each under its name.
"""

from flowgraph.record.listing import Bucket
from flowgraph.work_kind import WorkKind

# The key that turns the development on, as a refusal names it.
DEVELOPMENT_ENABLED = "development.enabled"

# The key that names the command a landing runs before main moves, as a refusal names it.
DEVELOPMENT_GATE = "development.gate"

# The key that says how a landing merges, as a refusal names it.
DEVELOPMENT_MERGE = "development.merge"

# The key that limits the work items started at once, as a refusal names it.
DEVELOPMENT_PARALLEL = "development.parallel"

# The key that names who drives the development, as a refusal names it.
DEVELOPMENT_DRIVER = "development.driver"

# The key that says where a work item is developed, as a refusal names it.
DEVELOPMENT_MODE = "development.mode"

# The key that sets the age a branch passes before status says so, as a refusal names it.
DEVELOPMENT_BRANCH_MAX = "development.branch_max"

# The key that names who approves a landing, as a refusal names it.
DEVELOPMENT_APPROVER = "development.approver"

# The key that names the paths of the tests, as a refusal names it.
DEVELOPMENT_TEST_PATHS = "development.test_paths"

# The key that names the paths two work items may both name, as a refusal names it.
DEVELOPMENT_SHARED_PATHS = "development.shared_paths"

# The key of the command a completion runs on the files of its Task, as a refusal names it.
DEVELOPMENT_LINT = "development.lint"

# The key that lists the folders the listing of fgraph about TERM --domains reads.
ABOUT_REGIONS = "about.regions"

# The key that lists the paths no listing of fgraph about and no fgraph shortfall reads.
ABOUT_EXCLUDE = "about.exclude"

# The key that names the tracker the record mirrors its items in, as a refusal names it.
TRACKER_NAME = "tracker.name"

# The key that names who pushes the record to the tracker, as a refusal names it.
TRACKER_APPROVER = "tracker.approver"

# The kinds of item of the record the tracker holds a counterpart of, as a key names each.
TRACKER_KINDS = tuple(WorkKind)


def tracker_type(kind: str) -> str:
    """The key that names the type of the counterpart of an item of that kind."""
    return f"tracker.type-{kind}"


def tracker_tag(kind: str) -> str:
    """The key that names the tag of the counterpart of an item of that kind."""
    return f"tracker.tag-{kind}"


# The key of the tag a blocked counterpart carries.
TRACKER_TAG_BLOCKED = "tracker.tag-blocked"

# The key of the tag an item of the tracker with no counterpart carries to be listed as new.
TRACKER_TAG_NEW = "tracker.tag-new"

# The key of the area path every counterpart of the record is put in.
TRACKER_AREA = "tracker.area"

# The key of the iteration path every counterpart of the record is put in.
TRACKER_ITERATION = "tracker.iteration"

# The key of the organization of Azure DevOps the counterparts of the record are in.
TRACKER_ORGANIZATION = "tracker.organization"

# The key of the project of that organization the counterparts of the record are in.
TRACKER_PROJECT = "tracker.project"

# The key of the file the token of the tracker is read from; the developer's alone to set.
TRACKER_TOKEN_FILE = "tracker.token-file"

# The key of how a pull resolves an edit of a title or a description; the developer's to set.
TRACKER_RESOLUTION_TEXT = "tracker.resolution-text"

# The key of the Azure DevOps team whose board shows the counterparts of the record.
TRACKER_TEAM = "tracker.team"


# The buckets of the flow a counterpart is in, as a key names each.
TRACKER_BUCKETS = tuple(Bucket)


def tracker_state(bucket: str) -> str:
    """The key that names the state of the counterpart of an item in that bucket."""
    return f"tracker.state-{bucket}"


def tracker_state_also(bucket: str) -> str:
    """The key that lists further states of the tracker read as that bucket."""
    return f"{tracker_state(bucket)}-also"


# The key that turns the commits of the record off, as a refusal names it.
GIT_COMMIT = "git.commit"

# The key that pushes main once a landing is whole.
DELIVERY_PUSH = "delivery.push"

# The key that tags main at the close of a Feature or, under close, of a work item alone.
DELIVERY_TAG = "delivery.tag"

# The key of the command a release runs, with its version, before it tags main.
DELIVERY_BUMP = "delivery.bump"

# The key of the command a delivery runs last: a landing after its merge, a release after its tag.
DELIVERY_INSTALL = "delivery.install"

# The key of the moment the install runs: at each landing and release, or at a release alone.
DELIVERY_INSTALL_AT = "delivery.install_at"

# The key that names who approves a release, as a refusal names it.
DELIVERY_APPROVER = "delivery.approver"

# The key of how the remote main takes the commits of main: a push, or a pull request alone.
DELIVERY_MAIN = "delivery.main"
