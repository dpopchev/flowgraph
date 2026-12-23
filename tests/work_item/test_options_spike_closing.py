"""A completed Spike of options holding a closing's answer is refused on read, as yes or no is."""

from datetime import UTC, datetime
from pathlib import Path

import pytest

from flowgraph.criterion import NO_COMMIT, make_comparison, make_decision
from flowgraph.spike import make_spike, make_spike_id
from flowgraph.task import make_task, make_task_id
from flowgraph.work_item import (
    WorkItemFileError,
    append_task,
    completed_work_item,
    read_work_item,
    started_work_item,
    with_completed_task,
    with_started_task,
    write_work_item,
)

SPIKE_ID = make_spike_id(1)
CREATED = datetime(2026, 1, 1, 12, 30, 15, tzinfo=UTC)
ON = datetime(2026, 1, 2, 9, 0, 0, tzinfo=UTC)
TASK = make_task(make_task_id(1), "a task title", "an output", "", CREATED)
OPTIONS = make_spike(
    SPIKE_ID,
    "a title",
    make_comparison(["one way", "another way"], ["its cost"]),
    "",
    CREATED,
)
COMPLETED = completed_work_item(
    with_completed_task(
        with_started_task(started_work_item(append_task(OPTIONS, TASK), ON), make_task_id(1), ON),
        make_task_id(1),
        ON,
        NO_COMMIT,
    ),
    ON,
    NO_COMMIT,
    make_decision("take one way", "one way"),
)


@pytest.mark.edge
def test_a_completed_spike_of_options_holding_an_answer_of_a_closing_is_refused_naming_the_file(
    tmp_path: Path,
) -> None:
    write_work_item(tmp_path, COMPLETED)
    path = tmp_path / "items" / "Q-0001.toml"
    answer = '[verified]\nanswer = "yes"\ntext = "it holds"\non = 2026-01-02T09:00:00Z\n'
    path.write_text(path.read_text("utf-8") + answer, "utf-8")
    with pytest.raises(
        WorkItemFileError,
        match=r"Q-0001\.toml holds no Spike: a Spike holds no answer of a closing: "
        r"fgraph verify takes none$",
    ):
        read_work_item(tmp_path, SPIKE_ID)
