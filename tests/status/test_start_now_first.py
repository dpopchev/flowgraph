"""The expected of S-0272: a Feature line is planned once its first work item has a Task."""

import pytest

from flowgraph.feature import FeatureRow
from flowgraph.status.next import NoLimit, start_now_ids, with_start_now
from flowgraph.status.under import in_show_order
from flowgraph.store.queue import make_queue
from flowgraph.story import make_story_id
from flowgraph.work_item import WorkItemRow
from tests.status.start_now_rows import row

pytestmark = pytest.mark.view

S1, S2 = make_story_id(1), make_story_id(2)


def marked(held: dict[str, WorkItemRow], order: list[str]) -> list[str]:
    """The ids that can start now from a Feature of those rows, shown in the queue given."""
    ids = {make_story_id(int(key[2:])): value for key, value in held.items()}
    shown = in_show_order(
        ids, list(ids), make_queue([make_story_id(int(each[2:])) for each in order])
    )
    line = FeatureRow("F-0001", "a feature", "backlog", 0, 2, work_items=shown)
    return start_now_ids(with_start_now([line], NoLimit(), 0))


def test_a_feature_whose_first_in_the_queue_holds_a_task_and_a_later_none_can_start() -> None:
    held = {"S-0001": row("S-0001", tasks=0), "S-0002": row("S-0002")}
    assert marked(held, ["S-0002", "S-0001"]) == ["F-0001"]


def test_a_feature_whose_first_in_the_queue_holds_no_task_cannot_start() -> None:
    held = {"S-0001": row("S-0001"), "S-0002": row("S-0002", tasks=0)}
    assert marked(held, ["S-0002", "S-0001"]) == []
