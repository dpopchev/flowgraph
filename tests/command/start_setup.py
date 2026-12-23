"""The shared setup of the start tests: the Feature, its Stories, the configs, the store."""

from collections.abc import Sequence
from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Never

from flowgraph.command.react import reacted
from flowgraph.command.start import start_feature_item
from flowgraph.criterion import NO_COMMIT, make_scenario
from flowgraph.development.scope import OutOfScopeError
from flowgraph.feature import (
    FeatureNotFoundError,
    FeatureState,
    completed_feature,
    make_feature,
    started_feature,
)
from flowgraph.item.commands import Written
from flowgraph.parent import FeatureId, Parent, make_feature_id
from flowgraph.record import Config, make_config
from flowgraph.store.queue import Queue, make_queue
from flowgraph.store.store import FeatureStore, Store
from flowgraph.story import STORY, make_story_id
from flowgraph.task import make_task, make_task_id
from flowgraph.work_item import (
    WorkItem,
    WorkItemState,
    append_task,
    completed_work_item,
    make_complexity,
    make_work_item,
    started_work_item,
    with_completed_task,
    with_started_task,
    work_item_row,
)

DAY = {number: datetime(2026, 1, number, tzinfo=UTC) for number in range(1, 9)}
NOW = datetime(2026, 2, 1, 9, 0, 0, tzinfo=UTC)
F1 = make_feature_id(1)
S1, S2, S3 = (make_story_id(number) for number in range(1, 4))
FEATURE = make_feature(F1, "a feature title", ["a criterion"], "", DAY[1])
STARTED = started_feature(FEATURE, DAY[5])
COMPLETED = completed_feature(STARTED, DAY[6], NO_COMMIT)
NO_QUEUE = make_queue([])
UNLIMITED = make_config("")
ONE_AT_ONCE = make_config("[development]\nenabled = true\nparallel = 1\n")
ONE_STARTED = make_config("[limits]\nstarted = 1\n")
DEVELOPED = make_config("[development]\nenabled = true\n")
DRIVEN_BY_AN_AGENT = make_config('[development]\nenabled = true\ndriver = "agent"\n')
AGENT_OFF = make_config('[development]\ndriver = "agent"\n')


def never(*_: object) -> Never:
    """A read or a write of the record that the start of a Feature never asks for."""
    raise AssertionError("a start reads the rows, the queue, the Feature and its work item")


def story(
    number: int, parent: Parent = F1, *, tasks: int = 1, complexity: str | None = None
) -> WorkItem:
    """The Story of that number in Backlog, added on the day of its number.

    It holds that many Tasks and that complexity, none by default.
    """
    criterion = make_scenario("a state", "an action", "another")
    held = None if complexity is None else make_complexity(complexity)
    item = make_work_item(
        make_story_id(number),
        f"title {number}",
        criterion,
        "",
        DAY[number],
        parent,
        complexity=held,
    )
    for _ in range(tasks):
        task = make_task(make_task_id(number), "a task title", "an output", "", DAY[number])
        item = append_task(item, task)
    return item


def started(number: int, parent: Parent = F1) -> WorkItemState:
    """The Story of that number, started on the day after it was added."""
    return started_work_item(story(number, parent), DAY[number + 1])


def completed(number: int, parent: Parent = F1) -> WorkItemState:
    """The Story of that number, completed with its one Task on the day after it was added."""
    on = DAY[number + 1]
    begun = with_started_task(started(number, parent), make_task_id(number), on)
    done = with_completed_task(begun, make_task_id(number), on, NO_COMMIT)
    return completed_work_item(done, on, NO_COMMIT)


@dataclass
class Saved:
    """What a start saved: the Features and the work items, in the order saved."""

    features: list[FeatureState] = field(default_factory=list[FeatureState])
    items: list[WorkItemState] = field(default_factory=list[WorkItemState])


def store(
    items: Sequence[WorkItemState],
    feature: FeatureState = FEATURE,
    queue: Queue = NO_QUEUE,
    saved: Saved | None = None,
    *,
    refuse_item: bool = False,
    restores: list[None] | None = None,
) -> Store:
    """The store of a record holding those Stories, that Feature and that queue.

    The save of a work item is refused when asked; each restore of its files is noted in
    `restores`, and one asked when it is None is a failure.
    """
    kept = Saved() if saved is None else saved
    held = {item.id: item for item in items}

    def save_work_item(item: WorkItemState) -> None:
        if refuse_item:
            raise OutOfScopeError("the work item is not written here")
        kept.items.append(item)

    def restore_files() -> None:
        if restores is None:
            never()
        else:
            restores.append(None)

    def load_feature(feature_id: FeatureId) -> FeatureState:
        if feature_id != feature.id:
            raise FeatureNotFoundError(feature_id)
        return feature

    return Store(
        find_work_item_rows=lambda kind: (
            [work_item_row(item) for item in items] if kind == STORY else []
        ),
        load_work_item=held.__getitem__,
        find_work_item_detail=never,
        find_task_ids=never,
        save_work_item=save_work_item,
        load_queue=lambda: queue,
        save_queue=never,
        find_changed_files=never,
        restore_files=restore_files,
        features=FeatureStore(load_feature, kept.features.append, lambda: ["F-0001"]),
    )


def start(
    items: Sequence[WorkItemState],
    feature: FeatureState = FEATURE,
    queue: Queue = NO_QUEUE,
    *,
    slug: str | None = None,
    config: Config = UNLIMITED,
    named: str = "F-0001",
    refuse_item: bool = False,
    restores: list[None] | None = None,
) -> tuple[Written, Saved]:
    """Start the Feature named on a record of those Stories; what it says and what it saved.

    The write is the move and the reactions run on it, as a command runs them.
    """
    saved = Saved()
    held = store(items, feature, queue, saved, refuse_item=refuse_item, restores=restores)
    moved = start_feature_item(named, slug, held, lambda: NOW, config)
    return reacted(moved, held, lambda: NOW, config), saved
