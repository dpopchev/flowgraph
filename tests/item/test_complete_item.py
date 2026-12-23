"""The completion of an item by its id: the work item saved alone, and what happened said."""

from collections.abc import Sequence
from datetime import UTC, datetime
from typing import Never

import pytest

from flowgraph.criterion import make_commit, make_scenario
from flowgraph.feature import FeatureState, make_feature, started_feature
from flowgraph.item.commands import Written
from flowgraph.item.happened import WorkItemCompleted
from flowgraph.item.moves import complete_item
from flowgraph.parent import FeatureId, make_feature_id
from flowgraph.record import make_config
from flowgraph.store.queue import make_queue
from flowgraph.store.store import FeatureStore, Store
from flowgraph.story import STORY, make_story_id
from flowgraph.task import OpenTaskError, make_task, make_task_id
from flowgraph.work_item import (
    WorkItem,
    WorkItemState,
    append_task,
    completed_work_item,
    make_work_item,
    removed_work_item,
    started_work_item,
    with_completed_task,
    with_started_task,
    work_item_row,
)

pytestmark = pytest.mark.command

DAY = {number: datetime(2026, 1, number, tzinfo=UTC) for number in range(1, 9)}
NOW = datetime(2026, 2, 1, 9, 0, 0, tzinfo=UTC)
COMMIT = make_commit("abc1234")
F1 = make_feature_id(1)
STARTED = started_feature(make_feature(F1, "a feature title", ["a criterion"], "", DAY[1]), DAY[5])
UNLIMITED = make_config("")

# What a completion saved, in the order saved.
type Saved = list[FeatureState | WorkItemState]


def never(*_: object) -> Never:
    """A read or a write of the record that a completion never asks for."""
    raise AssertionError("a completion reads the rows, the work items and the Feature")


def story(number: int) -> WorkItem:
    """The Story of that number under F-0001 in Backlog, added on the day of its number."""
    criterion = make_scenario("a state", "an action", "another")
    item = make_work_item(make_story_id(number), f"title {number}", criterion, "", DAY[number], F1)
    return append_task(item, make_task(make_task_id(number), "a task", "an output", "", DAY[1]))


def started(number: int) -> WorkItemState:
    """The Story of that number, started on the day after it was added, its Task started."""
    on = DAY[number + 1]
    return with_started_task(started_work_item(story(number), on), make_task_id(number), on)


def ready(number: int) -> WorkItemState:
    """The Story of that number, started, its one Task completed."""
    return with_completed_task(started(number), make_task_id(number), DAY[number + 1], COMMIT)


def removed(number: int) -> WorkItemState:
    """The Story of that number, removed from the Backlog."""
    return removed_work_item(story(number), "a reason", DAY[number + 1])


def store(items: Sequence[WorkItemState], saved: Saved) -> Store:
    """The store of a record holding those Stories under the started F-0001; it notes its saves."""
    held = {item.id: item for item in items}

    def load_feature(feature_id: FeatureId) -> FeatureState:
        return STARTED

    return Store(
        find_work_item_rows=lambda kind: (
            [work_item_row(item) for item in items] if kind == STORY else []
        ),
        load_work_item=held.__getitem__,
        find_work_item_detail=never,
        find_task_ids=never,
        save_work_item=saved.append,
        load_queue=lambda: make_queue([]),
        save_queue=never,
        find_changed_files=never,
        restore_files=never,
        features=FeatureStore(load_feature, saved.append, lambda: ["F-0001"]),
    )


def complete(items: Sequence[WorkItemState], item: str, saved: Saved) -> Written:
    """Complete the item named on a record of those Stories at the commit; what the write says."""
    return complete_item(item, "abc1234", store(items, saved), lambda: NOW, UNLIMITED)


def test_the_last_work_item_of_a_started_feature_is_saved_alone() -> None:
    saved: Saved = []
    complete([ready(1), removed(2)], "S-0001", saved)
    assert saved == [completed_work_item(ready(1), NOW, COMMIT)]


def test_the_completion_of_a_work_item_says_it_happened() -> None:
    written = complete([ready(1), removed(2)], "S-0001", [])
    assert written.happened == (WorkItemCompleted(completed_work_item(ready(1), NOW, COMMIT)),)


def test_the_completion_of_a_task_says_nothing_happened() -> None:
    written = complete([started(1), removed(2)], "T-0001", [])
    assert written.happened == ()


def test_a_refused_completion_saves_nothing() -> None:
    saved: Saved = []
    with pytest.raises(OpenTaskError):
        complete([started(1), removed(2)], "S-0001", saved)
    assert saved == []
