"""The Removed of status: the last removed first, by kind and number when at one time."""

import re
from collections.abc import Sequence
from datetime import UTC, datetime
from typing import Never

import pytest

from flowgraph.feature import FeatureState, make_feature, removed_feature
from flowgraph.item.commands import Store, status_item
from flowgraph.parent import make_feature_id
from flowgraph.record.queue import make_queue
from flowgraph.record.store import FeatureStore
from flowgraph.story import STORY
from flowgraph.work_item import WorkItemRow

pytestmark = pytest.mark.view

CREATED = datetime(2026, 1, 1, tzinfo=UTC)
EARLY = datetime(2026, 1, 2, tzinfo=UTC)
MIDDLE = datetime(2026, 1, 3, tzinfo=UTC)
LATE = datetime(2026, 1, 4, tzinfo=UTC)
ID_LINE = re.compile(r"^  ([A-Z]+-[0-9]{4})  ")


def never(*_: object) -> Never:
    """A read or a write that listing the record never asks for."""
    raise AssertionError("status reads the rows, the queue and the Features only")


def story(number: int, removed: datetime | None, created: datetime = CREATED) -> WorkItemRow:
    """The row of the removed Story of that number, removed at that time if one is held."""
    return WorkItemRow(
        f"S-000{number}",
        f"title {number}",
        "removed",
        reason="a reason",
        created=created,
        removed=removed,
    )


def feature(number: int, removed: datetime) -> FeatureState:
    """The Feature of that number, removed at that time."""
    added = make_feature(make_feature_id(number), f"feature {number}", ["a criterion"], "", CREATED)
    return removed_feature(added, "a reason", removed)


def store(rows: Sequence[WorkItemRow], features: Sequence[FeatureState] = ()) -> Store:
    """The store of a record holding those removed Stories and Features and no queue."""
    held = {each.id: each for each in features}
    return Store(
        find_work_item_rows=lambda kind: list(rows) if kind == STORY else [],
        load_work_item=never,
        find_work_item_detail=never,
        find_task_ids=never,
        save_work_item=never,
        load_queue=lambda: make_queue([]),
        save_queue=never,
        find_changed_files=never,
        restore_files=never,
        features=FeatureStore(held.__getitem__, never, lambda: [f"F-000{n.number}" for n in held]),
    )


def listed(rows: Sequence[WorkItemRow], features: Sequence[FeatureState] = ()) -> list[str]:
    """The ids of the items status lists, in the order listed."""
    matches = (ID_LINE.match(line) for line in status_item(store(rows, features)).splitlines())
    return [match.group(1) for match in matches if match]


def test_the_work_item_removed_last_is_listed_first() -> None:
    rows = [story(1, EARLY), story(2, LATE), story(3, MIDDLE)]
    assert listed(rows) == ["S-0002", "S-0003", "S-0001"]


def test_work_items_removed_at_one_time_are_listed_by_kind_and_number() -> None:
    rows = [story(1, EARLY), story(2, EARLY), story(3, LATE)]
    assert listed(rows) == ["S-0003", "S-0001", "S-0002"]


def test_a_feature_removed_between_two_work_items_is_listed_between_them() -> None:
    rows = [story(1, EARLY), story(2, LATE)]
    assert listed(rows, [feature(1, MIDDLE)]) == ["S-0002", "F-0001", "S-0001"]


def test_a_feature_removed_at_the_time_of_a_work_item_follows_it() -> None:
    rows = [story(1, MIDDLE)]
    assert listed(rows, [feature(1, MIDDLE)]) == ["S-0001", "F-0001"]


def test_a_removed_work_item_with_no_removed_time_is_placed_by_the_time_it_was_added() -> None:
    rows = [story(1, None, created=LATE), story(2, EARLY)]
    assert listed(rows) == ["S-0001", "S-0002"]
