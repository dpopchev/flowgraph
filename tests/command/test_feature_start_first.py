"""The expected of S-0272: a Feature needs Tasks on its first work item in start order alone.

A later work item with no Task is refused at its own start; a complexity is asked of every one.
"""

import pytest

from flowgraph.command.start import check_planned, first_unplanned
from flowgraph.development.driver import NoComplexityError
from flowgraph.store.queue import make_queue
from flowgraph.task import NoTaskError
from tests.command.test_feature_start import (
    DEVELOPED,
    F1,
    S1,
    S2,
    S3,
    start,
    store,
    story,
)

pytestmark = pytest.mark.command


def test_a_feature_whose_later_work_item_has_no_task_starts_with_the_development_on() -> None:
    written, _ = start([story(1), story(2, tasks=0)], config=DEVELOPED)
    assert written.out == "started F-0001 with S-0001\n"


def test_the_first_work_item_in_the_queue_order_with_no_task_is_the_one_named() -> None:
    items = [story(1), story(2, tasks=0)]
    assert first_unplanned(F1, store(items, queue=make_queue([S2, S1]))) == S2


def test_a_later_work_item_in_the_queue_order_with_no_task_is_not_named() -> None:
    items = [story(1, tasks=0), story(2)]
    assert first_unplanned(F1, store(items, queue=make_queue([S2, S1]))) is None


def test_a_first_in_the_queue_with_no_task_is_refused_planned_naming_it() -> None:
    items = [story(1), story(2), story(3, tasks=0)]
    with pytest.raises(
        NoTaskError, match=r"^F-0001 cannot start: S-0003 has no Task to start with$"
    ):
        check_planned(F1, store(items, queue=make_queue([S3, S1, S2])), complexity=False)


def test_a_later_work_item_with_no_complexity_is_refused_planned_naming_it() -> None:
    items = [story(1, complexity="low"), story(2, tasks=0)]
    with pytest.raises(NoComplexityError, match=r"^F-0001 cannot start: S-0002 has no complexity"):
        check_planned(F1, store(items), complexity=True)
