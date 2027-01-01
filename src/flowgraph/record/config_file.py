"""What a config.toml may hold: a table per layer, each key with its type and its default.

Strict, so no value is read as another type; `flowgraph.record.config` builds the configuration
of it.
"""

from enum import StrEnum

from pydantic import BaseModel, ConfigDict, Field

from flowgraph.record.about import AboutTable
from flowgraph.record.archive import ArchiveTable
from flowgraph.record.layers import Approver, Driver, InstallAt, MainTakes, Merge, Mode, TagAt
from flowgraph.record.limits import LimitsTable
from flowgraph.record.listing import StatusTable, WatchTable
from flowgraph.record.time_zone import TimeTable


class _Table(BaseModel):
    """A table of the file: it takes the keys it names alone, each a value of its type as written.

    Strict, so that no value is read as another type: `"yes"` and `1` are no `true`.
    """

    model_config = ConfigDict(extra="forbid", strict=True)


class _GitTable(_Table):
    """What `[git]` holds; a key left out is its default."""

    commit: bool = True


class _DevelopmentTable(_Table):
    """What `[development]` holds; a key left out is its default."""

    enabled: bool = False
    parallel: int | None = Field(default=None, ge=1)
    # Not strict, so that the word of the file is read as the way of merging it names.
    merge: Merge = Field(default=Merge.MERGE_COMMIT, strict=False)
    # A text that holds a character other than a blank: an empty command line runs nothing.
    gate: str | None = Field(default=None, pattern=r"\S")
    # Not strict, so that the word of the file is read as the driver it names.
    driver: Driver = Field(default=Driver.DEVELOPER, strict=False)
    # Not strict, so that the word of the file is read as the mode it names.
    mode: Mode = Field(default=Mode.BRANCH, strict=False)
    # A whole number of days of 1 or more, then d: the age a branch passes before status says so.
    branch_max: str | None = Field(default=None, pattern=r"^[1-9][0-9]*d$")
    # Not strict, so that the word of the file is read as the approver it names.
    approver: Approver = Field(default=Approver.AGENT, strict=False)
    # Paths separated by commas, not blank: the files under them are the tests of a Task's red.
    test_paths: str = Field(default="tests/", pattern=r"\S")
    # Paths separated by commas, not blank: two started work items may both name files under them.
    shared_paths: str = Field(default="README.md, docs/", pattern=r"\S")
    # A command line, not blank: a completion runs it with the files of the Task appended.
    lint: str | None = Field(default=None, pattern=r"\S")


class _DeliveryTable(_Table):
    """What `[delivery]` holds; a key left out is its default."""

    push: bool = False
    # Not strict, so that the word of the file is read as the closes it names.
    tag: TagAt = Field(default=TagAt.NONE, strict=False)
    # A command line that holds {version}: the release puts its version in its place.
    bump: str | None = Field(default=None, pattern=r"\{version\}")
    # A command line, not blank: a landing and a release end by running it.
    install: str | None = Field(default=None, pattern=r"\S")
    # Not strict, so that the word of the file is read as the moment it names.
    install_at: InstallAt = Field(default=InstallAt.LANDING_AND_RELEASE, strict=False)
    # Not strict, so that the word of the file is read as the way the remote main takes it.
    main: MainTakes = Field(default=MainTakes.PUSH, strict=False)
    # Not strict, so that the word of the file is read as the approver it names.
    approver: Approver = Field(default=Approver.AGENT, strict=False)


class TrackerName(StrEnum):
    """The trackers a record may name: each is its word in the file."""

    AZURE_DEVOPS = "azure-devops"


class Resolution(StrEnum):
    """What a pull does with a drift of one kind: each is its word in the file.

    RECORD puts the counterpart back to the item, TRACKER takes its value into the item, ASK
    takes nothing and lists the drift until it is answered.
    """

    RECORD = "record"
    TRACKER = "tracker"
    ASK = "ask"


# A list of names separated by commas, each with a character other than a blank or a comma.
_NAMES = r"^[^,]*[^,\s][^,]*(,[^,]*[^,\s][^,]*)*$"


class TrackerTable(_Table):
    """What `[tracker]` holds; a key left out is none, which is no tracker set."""

    # Not strict, so that the word of the file is read as the tracker it names.
    name: TrackerName | None = Field(default=None, strict=False)
    # Not strict, so that the word of the file is read as the approver it names.
    approver: Approver = Field(default=Approver.AGENT, strict=False)
    # A text that holds a character other than a blank: the type of the counterpart of a kind.
    type_feature: str | None = Field(default=None, alias="type-feature", pattern=r"\S")
    type_story: str | None = Field(default=None, alias="type-story", pattern=r"\S")
    type_bug: str | None = Field(default=None, alias="type-bug", pattern=r"\S")
    type_spike: str | None = Field(default=None, alias="type-spike", pattern=r"\S")
    type_upkeep: str | None = Field(default=None, alias="type-upkeep", pattern=r"\S")
    type_risk: str | None = Field(default=None, alias="type-risk", pattern=r"\S")
    # A text that holds a character other than a blank: the state of the counterpart of a bucket.
    state_backlog: str | None = Field(default=None, alias="state-backlog", pattern=r"\S")
    state_in_progress: str | None = Field(default=None, alias="state-in-progress", pattern=r"\S")
    state_completed: str | None = Field(default=None, alias="state-completed", pattern=r"\S")
    state_removed: str | None = Field(default=None, alias="state-removed", pattern=r"\S")
    # State names separated by commas, each with a character other than a blank: further states of
    # the tracker read as the bucket, as the state of its key is.
    state_backlog_also: str | None = Field(default=None, alias="state-backlog-also", pattern=_NAMES)
    state_in_progress_also: str | None = Field(
        default=None, alias="state-in-progress-also", pattern=_NAMES
    )
    state_completed_also: str | None = Field(
        default=None, alias="state-completed-also", pattern=_NAMES
    )
    state_removed_also: str | None = Field(default=None, alias="state-removed-also", pattern=_NAMES)
    # A text that holds a character other than a blank: the area and the iteration of the record.
    area: str | None = Field(default=None, pattern=r"\S")
    iteration: str | None = Field(default=None, pattern=r"\S")
    # A text that holds a character other than a blank: where the counterparts are, in the tracker.
    organization: str | None = Field(default=None, pattern=r"\S")
    project: str | None = Field(default=None, pattern=r"\S")
    # A path, not blank: the file the token of the tracker is read from.
    token_file: str | None = Field(default=None, alias="token-file", pattern=r"\S")
    # A text that holds a character other than a blank: the tag of the counterpart of a kind.
    tag_feature: str | None = Field(default=None, alias="tag-feature", pattern=r"\S")
    tag_story: str | None = Field(default=None, alias="tag-story", pattern=r"\S")
    tag_bug: str | None = Field(default=None, alias="tag-bug", pattern=r"\S")
    tag_spike: str | None = Field(default=None, alias="tag-spike", pattern=r"\S")
    tag_upkeep: str | None = Field(default=None, alias="tag-upkeep", pattern=r"\S")
    tag_risk: str | None = Field(default=None, alias="tag-risk", pattern=r"\S")
    # A text that holds a character other than a blank: the tag of a blocked counterpart.
    tag_blocked: str = Field(default="blocked", alias="tag-blocked", pattern=r"\S")
    # A text that holds a character other than a blank: the tag that makes an item new.
    tag_new: str = Field(default="fgraph", alias="tag-new", pattern=r"\S")
    # Not strict, so that the word of the file is read as the resolution it names.
    resolution_text: Resolution = Field(
        default=Resolution.ASK, alias="resolution-text", strict=False
    )
    # A text that holds a character other than a blank: the team whose board shows them.
    team: str | None = Field(default=None, pattern=r"\S")


class ConfigFile(_Table):
    """What the file holds: a table per layer; a table left out holds its defaults."""

    git: _GitTable = _GitTable()
    development: _DevelopmentTable = _DevelopmentTable()
    delivery: _DeliveryTable = _DeliveryTable()
    about: AboutTable = AboutTable()
    archive: ArchiveTable = ArchiveTable()
    limits: LimitsTable = LimitsTable()
    status: StatusTable = StatusTable()
    watch: WatchTable = WatchTable()
    time: TimeTable = TimeTable()
    tracker: TrackerTable = TrackerTable()


def dotted_keys() -> frozenset[str]:
    """The dotted name of every key the file may hold: its table, then its key or alias.

    Read from the fields of ConfigFile, so a key added there is named here with no second edit.
    """
    return frozenset(
        f"{table}.{key.alias or name}"
        for table, layer in ConfigFile.model_fields.items()
        for name, key in _table_model(layer.annotation).model_fields.items()
    )


def _table_model(annotation: object) -> type[BaseModel]:
    """The model of a table of the file; raises TypeError for a field that is no table."""
    if isinstance(annotation, type) and issubclass(annotation, BaseModel):
        return annotation
    raise TypeError(f"not a table of the file: {annotation!r}")
