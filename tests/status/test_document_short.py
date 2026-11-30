"""The short JSON document of status: each bucket cut to its top, no work item holding its Tasks."""

import json
from collections.abc import Sequence
from datetime import UTC, datetime
from typing import Any

import pytest

from flowgraph.feature import FeatureRow
from flowgraph.status.document import status_short_json
from flowgraph.status.tops import WHOLE, Tops, same_top
from flowgraph.task import TaskRow
from flowgraph.work_item import WorkItemRow

pytestmark = pytest.mark.view

CREATED = datetime(2026, 1, 1, tzinfo=UTC)


def story(item: str, state: str = "backlog", **more: Any) -> WorkItemRow:
    """A Story in that state."""
    return WorkItemRow(item, "a title", state, created=CREATED, **more)


def task(item: str, state: str, **more: Any) -> TaskRow:
    """A Task in that state."""
    return TaskRow(item, "a task", "an output", "", state, **more)


def feature(
    item: str = "F-0001", bucket: str = "backlog", completed: int = 0, **more: Any
) -> FeatureRow:
    """A Feature in that bucket holding two work items, that many of them completed."""
    return FeatureRow(item, "a feature", bucket, completed, 2, **more)


def short(rows: Sequence[WorkItemRow | FeatureRow], tops: Tops) -> dict[str, Any]:
    """The short document of the rows under those tops, parsed."""
    return json.loads(status_short_json(rows, tops))


def bucket(
    rows: Sequence[WorkItemRow | FeatureRow], name: str, tops: Tops = WHOLE
) -> dict[str, Any]:
    """The bucket of that name of the short document of the rows."""
    return next(each for each in short(rows, tops)["buckets"] if each["name"] == name)


def marked() -> list[WorkItemRow]:
    """Seven Stories of the Backlog, the first marked as able to start."""
    return [story("S-0001", next_to_start=True), *seven()[1:]]


def seven() -> list[WorkItemRow]:
    """Seven Stories of the Backlog."""
    return [story(f"S-{number:04d}") for number in range(1, 8)]


def started() -> WorkItemRow:
    """A started Story with a completed Task and a Task of the backlog."""
    tasks = [task("T-0001", "completed"), task("T-0002", "backlog")]
    return story("S-0001", "started", tasks=tasks)


def test_a_bucket_under_a_top_of_one_lists_its_first_item_alone() -> None:
    assert [each["id"] for each in bucket(seven(), "backlog", same_top(1))["items"]] == ["S-0001"]


def test_a_bucket_keeps_the_count_of_all_its_items() -> None:
    assert bucket(seven(), "backlog", same_top(1))["count"] == 7


def test_a_top_of_none_lists_every_item() -> None:
    assert len(bucket(seven(), "backlog", same_top(None))["items"]) == 7


def test_a_work_item_holds_no_key_tasks() -> None:
    assert "tasks" not in bucket([started()], "in-progress")["items"][0]


def test_a_work_item_keeps_its_progress() -> None:
    assert bucket([started()], "in-progress")["items"][0]["progress"] == {
        "completed": 1,
        "total": 2,
    }


def test_a_work_item_under_a_feature_holds_no_key_tasks() -> None:
    row = feature(work_items=(started(),))
    assert "tasks" not in bucket([row], "backlog")["items"][0]["work_items"][0]


def test_can_start_names_an_id_the_top_leaves_out() -> None:
    assert short(marked(), same_top(0))["can_start"] == ["S-0001"]


def test_next_to_start_is_the_first_of_can_start() -> None:
    document = short(marked(), same_top(0))
    assert document["next_to_start"] == document["can_start"][0]


def test_the_document_holds_the_four_buckets() -> None:
    assert [each["name"] for each in short([], WHOLE)["buckets"]] == [
        "backlog",
        "in-progress",
        "completed",
        "removed",
    ]


def test_the_text_ends_with_a_newline() -> None:
    assert status_short_json([], WHOLE).endswith("}\n")
