"""The shared store of the show tests: S-0001 in a given state, with one completed Task."""

from typing import Never

from flowgraph.feature import FeatureNotFoundError, FeatureState
from flowgraph.parent import FeatureId
from flowgraph.store.store import FeatureStore, Store
from flowgraph.task import TaskRow
from flowgraph.work_item import WorkItemDetail

TASKS = [TaskRow("T-0001", "a task", "an output", "how", "completed", commit="abc1234")]


def never(*_: object) -> Never:
    """A read or a write of the record that the view never asks for."""
    raise AssertionError("the view reads the detail and the rows of the work items alone")


def held(feature_id: FeatureId) -> FeatureState:
    """The record of no Feature."""
    raise FeatureNotFoundError(feature_id)


def detail(state: str) -> WorkItemDetail:
    """S-0001 in that state, with one completed Task."""
    return WorkItemDetail("S-0001", "a title", state, "", TASKS, commit="3e9ae5c1f0")


def store(state: str) -> Store:
    """A store whose record holds S-0001 in that state."""
    return Store(
        find_work_item_rows=lambda _: [],
        load_work_item=never,
        find_work_item_detail=lambda _: detail(state),
        find_task_ids=never,
        save_work_item=never,
        load_queue=never,
        save_queue=never,
        find_changed_files=never,
        restore_files=never,
        features=FeatureStore(held, never, list),
    )
