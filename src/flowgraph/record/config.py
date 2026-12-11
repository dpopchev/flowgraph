"""The configuration of a record: the layers it turns on, kept as `config.toml` in the record.

The file holds a table per layer, each key with its default, so a record without the file holds
the defaults. The commits fgraph makes of the writes of the record are on unless `[git] commit =
false`. The development -- the branch and the worktree of a start, the scoping of a branch, the
landing -- is off unless `[development] enabled = true`. The layers build on each other: the
branch of a work item carries its record, so the development needs the commits. `[development]
parallel` is the most work items started at once; it has no default, so left out nothing limits
them. `[development] merge` is how a landing merges: `merge-commit` unless it names `squash`,
`fast-forward` or `pull-request`. `[development] gate` is the one command line a landing runs
before main moves; it has no default either, so left out a landing runs none. `[development]
driver` names who drives the development: `developer` unless it names `agent`. `[development]
mode` is where a work item is developed: `branch` unless it names `trunk`, which makes no branch
and holds one started work item, so its `parallel` is 1 left out and a number above 1 is
refused. `[development] branch_max` is an age in whole days, `1d`, with no default: left out no
age is said. `[development] approver` names who approves a landing: `agent` unless it names
`developer`, whose landing waits for the developer (`fgraph land --approved`).
`[development] test_paths` names the paths of the tests, separated by commas: `tests/` unless it
names others; the red proof of a Task takes the files under them from the Task's commit.
`[development] shared_paths` names the paths two started work items may both name, separated by
commas: `README.md, docs/` unless it names others. `[development] lint` is the command line a
completion runs with the files of the Task appended; it has no default, so left out a
completion runs none.
`[delivery] bump` is the command line a release runs, with `{version}` put in place, before it
tags; it has no default, so left out a release bumps nothing. `[delivery] install` is the command
line a landing and a release end by running; it has no default either.
`[delivery] push = true` pushes main once a landing is whole; it is false by
default. `[delivery] tag` tags main with its version at `feature-close`, `close` (a work item
alone too) or never, `none`, the default. `[archive] board` is the path of the `.board/` of
board 1 the record points at, with no default, so left out the record points at none. `[limits]
started` and `agent` limit the work items started and the work items an agent holds. Each layer
is a value (`flowgraph.record.layers`). `[status]` sets how many lines each bucket lists and
`[watch] buckets` the buckets a frame of watch shows (`flowgraph.record.listing`).
`[tracker] name` names the tracker the record mirrors its items in, `azure-devops`, with no
default: left out no tracker is set, and `fgraph tracker plan` says so. What a file
refused says is `flowgraph.record.config_refusal`, and the tables of the file are
`flowgraph.record.config_file`.
"""

import tomllib
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from pathlib import Path

from pydantic import ValidationError

import flowgraph.record.config_key as config_key
from flowgraph.record.archive import Archive, make_archive
from flowgraph.record.config_file import ConfigFile, TrackerName, TrackerTable
from flowgraph.record.config_refusal import refusal
from flowgraph.record.config_text import settings_text
from flowgraph.record.layers import (
    NO_MAX,
    NOT_BUMPED,
    NOT_INSTALLED,
    UNGATED,
    UNLIMITED,
    BumpedBy,
    Delivery,
    Development,
    Gated,
    Git,
    InstalledBy,
    MaxDays,
    Mode,
    Parallel,
)
from flowgraph.record.limits import Limits, make_limits
from flowgraph.record.listing import (
    StatusLists,
    WatchShows,
    make_status_lists,
    make_watch_shows,
)
from flowgraph.record.time_zone import TimeZone, make_time_zone

# The dotted names of the keys, offered here as the importers name them; defined in config_key.
DELIVERY_BUMP = config_key.DELIVERY_BUMP
DELIVERY_INSTALL = config_key.DELIVERY_INSTALL
DELIVERY_PUSH = config_key.DELIVERY_PUSH
DELIVERY_TAG = config_key.DELIVERY_TAG
DEVELOPMENT_APPROVER = config_key.DEVELOPMENT_APPROVER
DEVELOPMENT_BRANCH_MAX = config_key.DEVELOPMENT_BRANCH_MAX
DEVELOPMENT_DRIVER = config_key.DEVELOPMENT_DRIVER
DEVELOPMENT_ENABLED = config_key.DEVELOPMENT_ENABLED
DEVELOPMENT_GATE = config_key.DEVELOPMENT_GATE
DEVELOPMENT_LINT = config_key.DEVELOPMENT_LINT
DEVELOPMENT_MERGE = config_key.DEVELOPMENT_MERGE
DEVELOPMENT_MODE = config_key.DEVELOPMENT_MODE
DEVELOPMENT_PARALLEL = config_key.DEVELOPMENT_PARALLEL
DEVELOPMENT_SHARED_PATHS = config_key.DEVELOPMENT_SHARED_PATHS
DEVELOPMENT_TEST_PATHS = config_key.DEVELOPMENT_TEST_PATHS
GIT_COMMIT = config_key.GIT_COMMIT
TRACKER_AREA = config_key.TRACKER_AREA
TRACKER_BUCKETS = config_key.TRACKER_BUCKETS
TRACKER_ITERATION = config_key.TRACKER_ITERATION
TRACKER_KINDS = config_key.TRACKER_KINDS
TRACKER_NAME = config_key.TRACKER_NAME
tracker_state = config_key.tracker_state
tracker_tag = config_key.tracker_tag
tracker_type = config_key.tracker_type

# The file of the configuration inside a record.
CONFIG = "config.toml"


@dataclass(frozen=True)
class Tracker:
    """The tracker table of the configuration: the tracker the record names, none when unset."""

    name: TrackerName | None
    types: Mapping[str, str]
    states: Mapping[str, str]
    tags: Mapping[str, str]
    area: str | None
    iteration: str | None


@dataclass(frozen=True)
class Config:
    """The configuration of a record: one value per layer, each built from its table."""

    git: Git
    development: Development
    delivery: Delivery
    archive: Archive
    limits: Limits
    status: StatusLists
    watch: WatchShows
    time: TimeZone
    tracker: Tracker


# The configuration of the record in that directory; the defaults when it holds no config.toml.
LoadConfig = Callable[[Path], Config]

# The settings of a record: the keys its config.toml writes, each with its value, by table.
# Plain data: a key the file leaves out is left out, where the configuration holds its default.
Settings = Mapping[str, Mapping[str, object]]

# The settings of the record, whole; none when it holds no config.toml.
LoadSettings = Callable[[], Settings]

# Save the settings whole.
SaveSettings = Callable[[Settings], None]


class ConfigError(ValueError):
    """A config.toml that holds no configuration; names the table or the key refused."""


def _make_tracker(table: TrackerTable) -> Tracker:
    """The tracker of the table: its name, and the type of each kind that has one."""
    types = {
        "feature": table.type_feature,
        "story": table.type_story,
        "bug": table.type_bug,
        "spike": table.type_spike,
        "upkeep": table.type_upkeep,
    }
    states = {
        "backlog": table.state_backlog,
        "in-progress": table.state_in_progress,
        "completed": table.state_completed,
        "removed": table.state_removed,
    }
    tags = {
        "feature": table.tag_feature,
        "story": table.tag_story,
        "bug": table.tag_bug,
        "spike": table.tag_spike,
        "upkeep": table.tag_upkeep,
    }
    return Tracker(
        name=table.name,
        types={kind: kept for kind, kept in types.items() if kept is not None},
        states={bucket: kept for bucket, kept in states.items() if kept is not None},
        tags={kind: kept for kind, kept in tags.items() if kept is not None},
        area=table.area,
        iteration=table.iteration,
    )


def make_config(text: str) -> Config:
    """The configuration the text of a config.toml holds; a key it leaves out is its default.

    Raises ConfigError naming the first table or key the configuration does not have, or whose
    value is of another type than the key takes, a count below 1, no way of merging, a blank
    gate, a bump without {version}, a blank install or archive path, no word of a tag or no age in
    days, and when the text is no TOML; naming both keys when it turns the development on with the
    commits off, or the trunk with a parallel above 1; on the trunk the parallel left out is 1, with
    the development off too.
    """
    try:
        held = ConfigFile.model_validate(tomllib.loads(text))
    except tomllib.TOMLDecodeError as error:
        raise ConfigError(f"no TOML: {error}") from error
    except ValidationError as error:
        raise ConfigError(refusal(error)) from error
    if held.development.enabled and not held.git.commit:
        raise ConfigError(
            f"{DEVELOPMENT_ENABLED} is true while {GIT_COMMIT} is false:"
            " the development needs the commits of the record"
        )
    most = held.development.parallel
    command = held.development.gate
    mode = held.development.mode
    if mode is Mode.TRUNK and most not in (None, 1):
        raise ConfigError(
            f"{DEVELOPMENT_PARALLEL} is {most} while {DEVELOPMENT_MODE} is trunk:"
            " the trunk holds one started work item at a time"
        )
    limit = UNLIMITED if most is None else Parallel(most)
    age = held.development.branch_max
    development = Development(
        enabled=held.development.enabled,
        parallel=Parallel(1) if mode is Mode.TRUNK else limit,
        merge=held.development.merge,
        gate=UNGATED if command is None else Gated(command),
        driver=held.development.driver,
        mode=mode,
        branch_max=NO_MAX if age is None else MaxDays(int(age.removesuffix("d"))),
        approver=held.development.approver,
        test_paths=tuple(path.strip() for path in held.development.test_paths.split(",")),
        shared_paths=tuple(path.strip() for path in held.development.shared_paths.split(",")),
        lint=held.development.lint,
    )
    bump = held.delivery.bump
    install = held.delivery.install
    delivery = Delivery(
        push=held.delivery.push,
        tag=held.delivery.tag,
        bump=NOT_BUMPED if bump is None else BumpedBy(bump),
        install=NOT_INSTALLED if install is None else InstalledBy(install),
    )
    git = Git(commit=held.git.commit)
    return Config(
        git=git,
        development=development,
        delivery=delivery,
        archive=make_archive(held.archive),
        limits=make_limits(held.limits),
        status=make_status_lists(held.status),
        watch=make_watch_shows(held.watch),
        time=make_time_zone(held.time),
        tracker=_make_tracker(held.tracker),
    )


def make_settings(text: str) -> dict[str, dict[str, object]]:
    """The settings the text of a config.toml writes; a key it leaves out is left out.

    Raises ConfigError as make_config does: the settings are those of a configuration.
    """
    make_config(text)
    return tomllib.loads(text)


def _read[Held](record: Path, make: Callable[[str], Held]) -> Held:
    """What make builds of the config.toml of the record, of no text when it holds no file.

    Raises ConfigError naming the file and the key when the file holds no configuration.
    """
    path = record / CONFIG
    if not path.is_file():
        return make("")
    try:
        return make(path.read_text(encoding="utf-8"))
    except ConfigError as error:
        raise ConfigError(f"{path}: {error}") from error


def read_config(record: Path) -> Config:
    """Adapter: the configuration of the record, the defaults when it holds no config.toml.

    Raises ConfigError naming the file and the key when the file holds no configuration.
    """
    return _read(record, make_config)


def read_settings(record: Path) -> dict[str, dict[str, object]]:
    """Adapter: the settings the config.toml of the record writes, none when it holds no file.

    Raises ConfigError naming the file and the key when the file holds no configuration.
    """
    return _read(record, make_settings)


def write_settings(record: Path, settings: Settings) -> None:
    """Adapter: write the settings as the config.toml of the record.

    The file is written beside its path and read back through make_config before it replaces
    it. Raises ConfigError naming the key when the settings hold no configuration; the file is
    then as it was, and a record without one is left without.
    """
    path = record / CONFIG
    beside = path.with_name(f"{path.name}.tmp")
    beside.write_text(settings_text(settings), encoding="utf-8")
    try:
        make_config(beside.read_text(encoding="utf-8"))
    except ConfigError:
        beside.unlink()
        raise
    beside.replace(path)
