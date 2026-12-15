"""The store of a record: its reads and writes, each bound to its directory, kept as its files.

The kinds of work item a record holds are listed here, once, and those every command reads.
"""

import tomllib
from collections.abc import Callable
from dataclasses import dataclass
from functools import partial
from pathlib import Path
from typing import Never

from flowgraph import work_item
from flowgraph.bug import BUG
from flowgraph.feature import (
    FeatureNotFoundError,
    FeatureState,
    FindFeatureIds,
    LoadFeature,
    SaveFeature,
    feature_file,
    read_feature,
    read_feature_ids,
    write_feature,
)
from flowgraph.parent import FeatureId
from flowgraph.record.config import (
    CONFIG,
    LoadSettings,
    SaveSettings,
    Settings,
    read_settings,
    write_settings,
)
from flowgraph.record.journal import Change, changed_files, forget, noted, restore
from flowgraph.record.location import ITEMS
from flowgraph.record.parse_memo import Parse
from flowgraph.risk import RISK
from flowgraph.spike import SPIKE
from flowgraph.store.inbox import FindInbox, read_inbox
from flowgraph.store.queue import LoadQueue, Queue, SaveQueue
from flowgraph.store.queue_file import QUEUE, read_queue, write_queue
from flowgraph.store.release_store import (
    NO_RELEASES,
    ReleaseStore,
    read_install,
    release_file,
    write_install,
)
from flowgraph.store.term_store import NO_TERMS, TermStore
from flowgraph.story import STORY
from flowgraph.term import (
    Term,
    delete_term,
    read_term,
    read_term_names,
    term_file,
    write_term,
)
from flowgraph.upkeep import UPKEEP
from flowgraph.work_item import (
    FindTaskIds,
    Kind,
    LoadWorkItem,
    SaveWorkItem,
    WorkItemDetail,
    WorkItemId,
    WorkItemRow,
    WorkItemState,
)

# The kinds of work item every command reads, in the order fgraph reads them.
KINDS: tuple[Kind, ...] = (STORY, UPKEEP, BUG, SPIKE)
# Every kind a record holds: the Risk is read by the commands taught to read it alone (S-0317).
HELD_KINDS: tuple[Kind, ...] = (*KINDS, RISK)

# The rows of the work items of that kind in the record; an empty list when it holds none.
FindKindRows = Callable[[Kind], list[WorkItemRow]]

# The work item of that id as plain data; raises WorkItemNotFoundError when the record holds none.
FindWorkItemDetail = Callable[[WorkItemId], WorkItemDetail]

# The files of the record written since the store was opened whose content changed.
FindChangedFiles = Callable[[], list[Path]]

# Put every file written since the store was opened back as it was before.
RestoreFiles = Callable[[], object]

# Clear what was written, so a later restore touches no file committed since.
ForgetFiles = Callable[[], object]

# True when the record holds a config.toml or an items directory; raises nothing.
HoldsRecord = Callable[[], bool]


def _holds_any() -> bool:
    """The holds_record of a store built without files: it holds a record."""
    return True


def holds_files(record: Path) -> bool:
    """Adapter: the record holds a config file, or an items directory."""
    return (record / CONFIG).is_file() or (record / ITEMS).is_dir()


@dataclass(frozen=True)
class FeatureStore:
    """The reads and writes of the Features of one record."""

    load_feature: LoadFeature
    save_feature: SaveFeature
    find_feature_ids: FindFeatureIds


class NoFeatureStoreError(Exception):
    """A Feature saved into a store that was built without the Features of its record."""


def _hold_none(feature_id: FeatureId) -> Never:
    """The load of a store that holds no Feature."""
    raise FeatureNotFoundError(feature_id)


def _take_none(feature: FeatureState) -> Never:
    """The save of a store that takes no Feature."""
    raise NoFeatureStoreError(f"this store keeps no Feature: {feature.title!r} is not saved")


# The Features of a store built without them: it holds none and takes none.
NO_FEATURES = FeatureStore(_hold_none, _take_none, list)


class NoSettingsStoreError(Exception):
    """Settings saved into a store that was built without the settings of its record."""


def _take_no_settings(settings: Settings) -> Never:
    """The save of a store that takes no settings."""
    raise NoSettingsStoreError("this store keeps no settings")


@dataclass(frozen=True)
class Store:
    """The reads and writes of one record, each already bound to its directory.

    A store built without its Features holds none, and so does one built without its terms or
    its settings. load_written is the load of a work item where its Tasks are written, set by a
    store composed across the worktrees of a repository; a store without it loads its own record.
    """

    find_work_item_rows: FindKindRows
    load_work_item: LoadWorkItem
    find_work_item_detail: FindWorkItemDetail
    find_task_ids: FindTaskIds
    save_work_item: SaveWorkItem
    load_queue: LoadQueue
    save_queue: SaveQueue
    find_changed_files: FindChangedFiles
    restore_files: RestoreFiles
    features: FeatureStore = NO_FEATURES
    terms: TermStore = NO_TERMS
    releases: ReleaseStore = NO_RELEASES
    load_settings: LoadSettings = dict
    save_settings: SaveSettings = _take_no_settings
    load_written: LoadWorkItem | None = None
    holds_record: HoldsRecord = _holds_any
    forget_files: ForgetFiles = object
    find_inbox: FindInbox = list


# The store of the record in that directory.
OpenStore = Callable[[Path], Store]


def read_every_task_id(record: Path, parse: Parse = tomllib.loads) -> list[str]:
    """Adapter: the ids of every Task of every kind in the record, as written, in no order."""
    return [task for kind in HELD_KINDS for task in work_item.read_task_ids(record, kind, parse)]


def open_files(record: Path, parse: Parse = tomllib.loads) -> Store:
    """The store of the record in that directory, kept as its files, each read through parse.

    It journals each file before it writes it, so it names the files a write changed and puts
    them back as they were. A memo of make_memo given as parse is shared by every store it opens.
    """
    journal: list[Change] = []

    def save_work_item(item: WorkItemState) -> None:
        nonlocal journal
        journal = noted(journal, work_item.work_item_path(record, item.id))
        work_item.write_work_item(record, item, HELD_KINDS)

    def save_queue(queue: Queue) -> None:
        nonlocal journal
        journal = noted(journal, record / QUEUE)
        write_queue(record, KINDS, queue)

    def save_feature(feature: FeatureState) -> None:
        nonlocal journal
        journal = noted(journal, feature_file(record, feature.id))
        write_feature(record, feature)

    def save_term(term: Term) -> None:
        nonlocal journal
        journal = noted(journal, term_file(record, term.name))
        write_term(record, term)

    def remove_term(name: str) -> None:
        nonlocal journal
        journal = noted(journal, term_file(record, name))
        delete_term(record, name)

    def save_install(tag: str, command: str) -> None:
        nonlocal journal
        journal = noted(journal, release_file(record, tag))
        write_install(record, tag, command)

    def save_settings(settings: Settings) -> None:
        nonlocal journal
        journal = noted(journal, record / CONFIG)
        write_settings(record, settings)

    features = FeatureStore(
        partial(read_feature, record, parse=parse), save_feature, partial(read_feature_ids, record)
    )
    terms = TermStore(
        partial(read_term, record, parse=parse),
        save_term,
        partial(read_term_names, record),
        remove_term,
    )
    return Store(
        find_work_item_rows=partial(work_item.read_work_item_rows, record, parse=parse),
        load_work_item=partial(work_item.read_work_item, record, kinds=HELD_KINDS, parse=parse),
        find_work_item_detail=partial(work_item.read_work_item_detail, record, parse=parse),
        find_task_ids=partial(read_every_task_id, record, parse),
        save_work_item=save_work_item,
        load_queue=partial(read_queue, record, KINDS, parse),
        save_queue=save_queue,
        find_changed_files=lambda: changed_files(journal),
        restore_files=lambda: restore(journal),
        forget_files=lambda: forget(journal),
        features=features,
        terms=terms,
        releases=ReleaseStore(partial(read_install, record, parse=parse), save_install),
        load_settings=partial(read_settings, record),
        save_settings=save_settings,
        holds_record=partial(holds_files, record),
        find_inbox=partial(read_inbox, record),
    )
