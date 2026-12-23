"""The one Task of a Spike: its built check and the refusal of a second Task (S-0311)."""

from dataclasses import replace
from datetime import UTC, datetime
from typing import Never

import pytest

from flowgraph.criterion import make_commit, make_hypothesis
from flowgraph.development.spike_task import (
    SpikeTaskError,
    check_one_task,
    check_spike_task_amended,
    spike_task_asked,
    spike_task_check,
    task_check_given,
)
from flowgraph.spike.model import make_spike, make_spike_id
from flowgraph.store.store import Store
from flowgraph.task import make_task, make_task_id
from flowgraph.work_item import (
    WorkItemState,
    append_task,
    started_work_item,
    with_completed_task,
    with_removed_task,
    with_started_task,
)

pytestmark = pytest.mark.command

CREATED = datetime(2026, 1, 1, tzinfo=UTC)
BUILT = (
    "fgraph show Q-0001 --format json | jq -e"
    " '.progress[] | select(.text | startswith(\"Proposed answer: \"))'"
)
HOLDS = "Q-0001 holds its one Task, T-0001: a Spike holds one Task"


def never(*_: object) -> Never:
    """A read or a write the check asks for in no case in which the test uses it."""
    raise AssertionError("the check asks nothing here")


def holding(item: WorkItemState) -> Store:
    """The store of a record holding that work item alone."""
    return Store(
        find_work_item_rows=never,
        load_work_item=lambda _: item,
        find_work_item_detail=never,
        find_task_ids=never,
        save_work_item=never,
        load_queue=never,
        save_queue=never,
        find_changed_files=never,
        restore_files=never,
    )


def spike_with_task() -> WorkItemState:
    """The Spike Q-0001 in Backlog holding the Task T-0001."""
    spike = make_spike(make_spike_id(1), "a title", make_hypothesis("a question?"), "", CREATED)
    task = make_task(make_task_id(1), "a title", "an output", "", CREATED, "true")
    return append_task(spike, task)


def started_with_task() -> WorkItemState:
    """The Spike Q-0001, started, holding T-0001 in Backlog."""
    return started_work_item(spike_with_task(), CREATED)  # pyright: ignore[reportArgumentType]


def test_the_built_check_reads_the_proposed_answer_of_the_spike() -> None:
    assert spike_task_check("Q-0001") == BUILT


def test_the_built_check_names_the_spike_by_its_id_in_full() -> None:
    assert spike_task_check("q1") == BUILT


def test_a_spike_task_with_no_check_and_the_development_on_is_asked_for() -> None:
    assert spike_task_asked("Q-0001", None, True)


def test_a_spike_task_with_a_check_is_not_asked_for() -> None:
    assert not spike_task_asked("Q-0001", "true", True)


def test_a_story_task_is_not_asked_for() -> None:
    assert not spike_task_asked("S-0001", None, True)


def test_a_spike_task_with_the_development_off_is_not_asked_for() -> None:
    assert not spike_task_asked("Q-0001", None, False)


def test_the_check_given_is_the_built_one_for_a_spike_with_none() -> None:
    assert task_check_given("Q-0001", None, True) == BUILT


def test_the_check_given_is_kept_for_a_spike_with_one() -> None:
    assert task_check_given("Q-0001", "true", True) == "true"


def test_the_check_given_is_none_for_a_story_with_none() -> None:
    assert task_check_given("S-0001", None, True) is None


def test_a_second_task_of_a_spike_is_refused() -> None:
    with pytest.raises(SpikeTaskError, match=HOLDS):
        check_one_task("Q-0001", True, holding(spike_with_task()))


def test_a_removed_task_is_not_counted() -> None:
    item = started_with_task()
    removed = with_removed_task(item, make_task_id(1), "a wrong brief", CREATED)
    assert check_one_task("Q-0001", True, holding(removed)) is None


def test_a_completed_task_is_counted() -> None:
    item = with_started_task(started_with_task(), make_task_id(1), CREATED)
    done = with_completed_task(item, make_task_id(1), CREATED, make_commit("3e9ae5c"))
    with pytest.raises(SpikeTaskError, match=HOLDS):
        check_one_task("Q-0001", True, holding(done))


def test_a_spike_with_the_development_off_takes_a_second_task() -> None:
    assert check_one_task("Q-0001", False, holding(spike_with_task())) is None


def test_a_story_as_parent_is_not_read() -> None:
    assert check_one_task("S-0001", True, holding(spike_with_task())) is None


def test_an_amend_with_no_check_reads_nothing() -> None:
    assert check_spike_task_amended("T-0001", None, holding(spike_with_task())) is None


def test_an_amend_of_an_id_that_is_no_task_reads_nothing() -> None:
    assert check_spike_task_amended("Q-0001", "true", holding(spike_with_task())) is None


def test_a_check_amended_into_a_task_no_spike_holds_is_not_refused() -> None:
    no_rows = replace(holding(spike_with_task()), find_work_item_rows=lambda _: [])
    assert check_spike_task_amended("T-0001", "true", no_rows) is None
