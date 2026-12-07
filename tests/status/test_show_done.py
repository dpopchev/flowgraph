"""The text of fgraph show of a completed work item ends with the Done block, and of no other."""

from pathlib import Path
from typing import Never

import pytest

from flowgraph.across.done_item import done_of
from flowgraph.across.feature_item import show_any_item
from flowgraph.feature import FeatureNotFoundError, FeatureState
from flowgraph.parent import FeatureId
from flowgraph.record import make_config
from flowgraph.status import show_text
from flowgraph.status.done import Answer, DoneStep, Step, done_text
from flowgraph.store.store import FeatureStore, Store
from flowgraph.task import TaskRow
from flowgraph.work_item import WorkItemDetail

pytestmark = pytest.mark.view

STEPS = [DoneStep(step, Answer.OFF) for step in Step]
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


def test_a_completed_work_item_ends_with_the_done_block() -> None:
    shown = show_any_item("S-0001", store("completed"), done_of=lambda _: STEPS)
    assert shown.endswith(done_text(STEPS))


def test_an_item_of_the_backlog_shows_no_block() -> None:
    shown = show_any_item("S-0001", store("backlog"), done_of=lambda _: STEPS)
    assert shown == show_text(detail("backlog"))


def test_a_completed_work_item_is_as_show_text_prints_it_before_the_block() -> None:
    shown = show_any_item("S-0001", store("completed"), done_of=lambda _: STEPS)
    assert shown == show_text(detail("completed")) + done_text(STEPS)


def test_show_text_alone_prints_no_block() -> None:
    assert "Done\n" not in show_text(detail("completed"))


def test_without_done_of_a_completed_work_item_shows_no_block() -> None:
    assert show_any_item("S-0001", store("completed")) == show_text(detail("completed"))


def test_with_no_git_work_tree_the_block_is_still_printed() -> None:
    steps = done_of(make_config(""), lambda _: None, Path())(detail("completed")) or []
    assert [(each.step, each.answer) for each in steps] == [
        (Step.MERGED, Answer.NO),
        (Step.TESTS, Answer.OFF),
        (Step.RECORD, Answer.NO),
        (Step.TAGGED, Answer.NO),
        (Step.PUSHED, Answer.OFF),
        (Step.INSTALLED, Answer.OFF),
    ]


def test_a_gate_set_answers_yes_for_the_tests() -> None:
    config = make_config('[development]\ngate = "make check"\n')
    steps = done_of(config, lambda _: None, Path())(detail("completed")) or []
    assert (steps[1].answer, steps[1].detail) == (Answer.YES, "make check")
